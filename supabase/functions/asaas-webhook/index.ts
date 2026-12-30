import "jsr:@supabase/functions-js/edge-runtime.d.ts";
import { createClient } from "npm:@supabase/supabase-js@2";

Deno.serve(async (req: Request) => {
  if (req.method !== "POST") {
    return new Response(JSON.stringify({ error: "Method not allowed" }), { status: 405 });
  }

  try {
    const expectedToken = (Deno.env.get("ASAAS_WEBHOOK_TOKEN") || "").trim();
    const receivedToken = (
      req.headers.get("asaas-access-token") ||
      req.headers.get("access_token") ||
      req.headers.get("x-asaas-access-token") ||
      ""
    ).trim();

    if (!expectedToken || receivedToken !== expectedToken) {
      console.warn("asaas-webhook 401 diag:", JSON.stringify({
        expectedSet: Boolean(expectedToken),
        expectedLen: expectedToken.length,
        receivedSet: Boolean(receivedToken),
        receivedLen: receivedToken.length,
        prefixMatch: Boolean(expectedToken && receivedToken && expectedToken.slice(0, 3) === receivedToken.slice(0, 3)),
        headers: [...req.headers.keys()].filter(k => !k.startsWith("x-forwarded") && !k.startsWith("cf-"))
      }));
      return new Response(JSON.stringify({ error: "Unauthorized webhook token" }), { status: 401 });
    }

    const payload = await req.json().catch(() => ({}));
    const event = String(payload?.event || "");
    const paymentId = String(payload?.payment?.id || "");
    if (!paymentId) {
      return new Response(JSON.stringify({ received: true, ignored: true }), { status: 200 });
    }

    const supabase = createClient(
      Deno.env.get("SUPABASE_URL")!,
      Deno.env.get("SUPABASE_SERVICE_ROLE_KEY")!
    );

    if (event === "PAYMENT_RECEIVED" || event === "PAYMENT_CONFIRMED") {
      const { data, error } = await supabase.rpc("fulfill_asaas_payment", {
        p_asaas_payment_id: paymentId,
      });
      if (error) throw error;
      return new Response(JSON.stringify({ received: true, result: data }), {
        status: 200,
        headers: { "Content-Type": "application/json" },
      });
    }

    if (event === "PAYMENT_REFUNDED") {
      // Retira os benefícios na mesma transação. Em caso de erro, responde 500 para o Asaas reenviar.
      const { data, error } = await supabase.rpc("refund_asaas_payment", {
        p_asaas_payment_id: paymentId,
      });
      if (error) throw error;
      return new Response(JSON.stringify({ received: true, result: data }), {
        status: 200,
        headers: { "Content-Type": "application/json" },
      });
    }

    if (event === "PAYMENT_DELETED" || event === "PAYMENT_OVERDUE") {
      await supabase.from("payment_orders").update({ status: "CANCELLED" }).eq("asaas_payment_id", paymentId).eq("status", "PENDING");
    }

    return new Response(JSON.stringify({ received: true, event }), {
      status: 200,
      headers: { "Content-Type": "application/json" },
    });
  } catch (err) {
    console.error("asaas-webhook error:", err);
    return new Response(JSON.stringify({ error: err instanceof Error ? err.message : "Webhook error" }), { status: 500 });
  }
});
