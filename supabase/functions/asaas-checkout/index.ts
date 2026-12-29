import "jsr:@supabase/functions-js/edge-runtime.d.ts";
import { createClient } from "npm:@supabase/supabase-js@2";

const CORS_HEADERS = {
  "Access-Control-Allow-Origin": "*",
  "Access-Control-Allow-Headers": "authorization, x-client-info, apikey, content-type",
  "Access-Control-Allow-Methods": "POST, OPTIONS",
};

function jsonRes(body: unknown, status = 200) {
  return new Response(JSON.stringify(body), {
    status,
    headers: { ...CORS_HEADERS, "Content-Type": "application/json" },
  });
}

function getAsaasBaseUrl(apiKey: string): string {
  const custom = Deno.env.get("ASAAS_BASE_URL");
  if (custom) return custom.replace(/\/$/, "");
  return apiKey.includes("hmlg")
    ? "https://api-sandbox.asaas.com/v3"
    : "https://api.asaas.com/v3";
}

async function asaasFetch(baseUrl: string, apiKey: string, path: string, init: RequestInit = {}) {
  const res = await fetch(`${baseUrl}${path}`, {
    ...init,
    headers: {
      accept: "application/json",
      "content-type": "application/json",
      access_token: apiKey,
      "User-Agent": "GrimholdRPG/1.0",
      ...(init.headers || {}),
    },
  });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    const msg = data?.errors?.[0]?.description || data?.message || `Asaas HTTP ${res.status}`;
    throw new Error(msg);
  }
  return data;
}

Deno.serve(async (req: Request) => {
  if (req.method === "OPTIONS") return new Response("ok", { headers: CORS_HEADERS });
  if (req.method !== "POST") return jsonRes({ error: "Method not allowed" }, 405);

  try {
    const authHeader = req.headers.get("Authorization") || "";
    const jwt = authHeader.replace(/^Bearer\s+/i, "").trim();
    if (!jwt) return jsonRes({ error: "Sessão expirada. Faça login novamente." }, 401);

    const supabaseUrl = Deno.env.get("SUPABASE_URL")!;
    const serviceRoleKey = Deno.env.get("SUPABASE_SERVICE_ROLE_KEY")!;
    const supabase = createClient(supabaseUrl, serviceRoleKey);

    const { data: userData, error: userErr } = await supabase.auth.getUser(jwt);
    if (userErr || !userData?.user) return jsonRes({ error: "Usuário não autenticado." }, 401);
    const user = userData.user;

    const asaasKey = (Deno.env.get("ASAAS_API_KEY") || "").trim();
    if (!asaasKey) {
      return jsonRes({
        code: "ASAAS_NOT_CONFIGURED",
        error: "Gateway Asaas ainda não configurado pelo administrador (falta o segredo ASAAS_API_KEY no Supabase).",
      }, 400);
    }
    const baseUrl = getAsaasBaseUrl(asaasKey);
    const body = await req.json().catch(() => ({}));

    // AÇÃO 1: Checar status de pagamento pendente (e confirmar instantaneamente se já recebido no Asaas)
    if (body.action === "check_status" && body.orderId) {
      const { data: ord } = await supabase
        .from("payment_orders")
        .select("*")
        .eq("id", body.orderId)
        .eq("user_id", user.id)
        .maybeSingle();

      if (!ord) return jsonRes({ error: "Pedido não encontrado." }, 404);
      if (ord.status === "PAID") return jsonRes({ status: "PAID", paid: true });

      if (ord.asaas_payment_id) {
        const pay = await asaasFetch(baseUrl, asaasKey, `/payments/${ord.asaas_payment_id}`);
        if (pay.status === "RECEIVED" || pay.status === "CONFIRMED") {
          await supabase.rpc("fulfill_asaas_payment", { p_asaas_payment_id: ord.asaas_payment_id });
          return jsonRes({ status: "PAID", paid: true });
        }
      }
      return jsonRes({ status: ord.status, paid: false });
    }

    // AÇÃO 2: Criar nova cobrança PIX ou Cartão no Asaas
    const productId = String(body.productId || "");
    const billingType = body.billingType === "CREDIT_CARD" ? "CREDIT_CARD" : "PIX";
    const customerName = String(body.customerName || "").trim();
    const cpfCnpj = String(body.cpfCnpj || "").replace(/\D/g, "");

    const { data: product } = await supabase
      .from("store_products")
      .select("*")
      .eq("id", productId)
      .eq("active", true)
      .maybeSingle();

    if (!product) return jsonRes({ error: "Produto inválido ou indisponível." }, 400);

    // Verifica duplicidade em produtos únicos (Fundador / Passe T1)
    const { data: ent } = await supabase
      .from("account_entitlements")
      .select("is_founder, season_pass_premium")
      .eq("user_id", user.id)
      .maybeSingle();

    if (product.grants_founder && ent?.is_founder) {
      return jsonRes({ error: "Você já possui o Pacote Fundador nesta conta!" }, 400);
    }
    if (product.grants_season_pass && ent?.season_pass_premium) {
      return jsonRes({ error: "O Passe de Temporada Premium já está ativo nesta conta!" }, 400);
    }

    // Reutiliza ou cria o cliente no Asaas
    const { data: prof } = await supabase
      .from("profiles")
      .select("display_name, asaas_customer_id")
      .eq("id", user.id)
      .maybeSingle();

    let asaasCustomerId = prof?.asaas_customer_id || "";
    if (!asaasCustomerId) {
      if (!customerName || customerName.length < 3) {
        return jsonRes({ code: "NEED_CUSTOMER_INFO", error: "Informe seu Nome Completo e CPF para emitir a cobrança PIX/Cartão." }, 400);
      }
      if (cpfCnpj.length !== 11 && cpfCnpj.length !== 14) {
        return jsonRes({ code: "NEED_CUSTOMER_INFO", error: "Informe um CPF (11 dígitos) ou CNPJ (14 dígitos) válido." }, 400);
      }
      const created = await asaasFetch(baseUrl, asaasKey, "/customers", {
        method: "POST",
        body: JSON.stringify({
          name: customerName,
          email: user.email,
          cpfCnpj,
          externalReference: user.id,
          notificationDisabled: true,
        }),
      });
      asaasCustomerId = created.id;
      await supabase.from("profiles").update({ asaas_customer_id: asaasCustomerId }).eq("id", user.id);
    }

    // Cria ordem local pendente
    const { data: order, error: ordErr } = await supabase
      .from("payment_orders")
      .insert({
        user_id: user.id,
        product_id: product.id,
        billing_type: billingType,
        amount_brl: product.price_brl,
        status: "PENDING",
      })
      .select("*")
      .single();

    if (ordErr || !order) throw new Error(ordErr?.message || "Erro ao registrar pedido.");

    // Data de vencimento: amanhã (garante validade em qualquer fuso BR)
    const due = new Date(Date.now() + 24 * 60 * 60 * 1000).toISOString().slice(0, 10);
    const payment = await asaasFetch(baseUrl, asaasKey, "/payments", {
      method: "POST",
      body: JSON.stringify({
        customer: asaasCustomerId,
        billingType,
        value: Number(product.price_brl),
        dueDate: due,
        description: `Grimhold RPG - ${product.title}`,
        externalReference: order.id,
      }),
    });

    let pixPayload: string | null = null;
    let pixQrBase64: string | null = null;
    if (billingType === "PIX") {
      const qr = await asaasFetch(baseUrl, asaasKey, `/payments/${payment.id}/pixQrCode`);
      pixPayload = qr.payload || null;
      pixQrBase64 = qr.encodedImage || null;
    }

    await supabase
      .from("payment_orders")
      .update({
        asaas_payment_id: payment.id,
        invoice_url: payment.invoiceUrl || null,
        pix_payload: pixPayload,
        pix_qr_base64: pixQrBase64,
      })
      .eq("id", order.id);

    return jsonRes({
      orderId: order.id,
      asaasPaymentId: payment.id,
      billingType,
      amountBrl: Number(product.price_brl),
      invoiceUrl: payment.invoiceUrl || null,
      pixPayload,
      pixQrBase64,
    });
  } catch (err) {
    console.error("asaas-checkout error:", err);
    return jsonRes({ error: err instanceof Error ? err.message : "Erro ao processar pagamento." }, 400);
  }
});
