"""Cria a arte bruta das heroínas (Guerreira, Maga e Ladina) com o Stable Diffusion XL 1.0.

As poses partem das poses dos heróis originais, para manter tamanho, postura e arma. Depois rode acabar.py.
Modelo: SDXL base 1.0 (licença OpenRAIL++-M), pasta no formato do diffusers.
Uso:  pip install torch diffusers transformers accelerate pillow numpy
      python gerar.py PASTA_DO_MODELO PASTA_DE_SAIDA [nome ...]
"""
import pathlib
import sys

import torch
from diffusers import DPMSolverMultistepScheduler, StableDiffusionXLImg2ImgPipeline, StableDiffusionXLInpaintPipeline, StableDiffusionXLPipeline
from PIL import Image, ImageDraw, ImageFilter

SPRITES = pathlib.Path(__file__).resolve().parents[2] / 'assets/sprites25d'
RETRATO = ('dark fantasy oil painting, realistic digital painting, dramatic rim light, dark smoky background with drifting embers, '
           'highly detailed, game character portrait art')
CORPO = 'full body, plain flat gray background, dark fantasy game sprite, realistic painted art, dark outline'
SEM_RETRATO = ('male, man, beard, muscular bulky, nude, cleavage, bikini armor, bare midriff, deformed, bad anatomy, extra fingers, extra limbs, '
               'blurry, lowres, text, watermark, signature, frame, border, anime, cartoon, 3d render, photo')
SEM_CORPO = ('man, male, helmet, horns, mask, face covered, bulky, bare legs, bare skin, cleavage, nude, bikini armor, deformed, extra limbs, '
             'extra weapons, blurry, text, watermark, scenery, anime')
G = "beautiful female knight, woman's face visible, long blonde braided hair, feminine figure, slim waist, ornate dark steel full plate armor, torn red cape"
M = "beautiful sorceress, woman's face visible, long silver hair, feminine figure, slim waist, dark purple robe with gold embroidery"
L = "beautiful female rogue, woman's face visible, long red hair, feminine figure, slim waist, dark leather armor, trousers, tall boots, red scarf"

RETRATOS = {
    'retrato_warrior': (11, "waist-up portrait of a beautiful fierce female knight, adult woman, long braided blonde hair, no helmet, face visible, feminine face, "
                            "ornate engraved steel plate armor fitted to a woman's body, red torn cape, holding a longsword, "),
    'retrato_mage': (21, 'waist-up portrait of a beautiful mysterious sorceress, adult woman, long flowing silver hair, violet eyes, feminine face, elegant dark '
                         'purple robe with gold embroidery, hood down, holding a wooden staff with glowing purple crystal, '),
    'retrato_rogue': (31, 'waist-up portrait of a beautiful cunning female rogue assassin, adult woman, long wavy auburn red hair, amber eyes, feminine face, fitted '
                          'dark leather armor, red scarf around neck, open hood, holding two curved daggers, '),
}
# nome: (pose de partida, tamanho da tela, texto). Aqui a partida é a pose original; na primeira vez foi um rascunho dela com cabelo.
POSES = {
    'warrior_idle': ('hero_warrior_idle.png', (960, 1088), G + ', battle stance holding a rune greatsword in both hands'),
    'warrior_attack': ('hero_warrior_attack.png', (1024, 1024), G + ', lunging, swinging a glowing rune greatsword down'),
    'mage_idle': ('hero_mage_idle.png', (896, 1152), M + ', standing holding a staff with purple crystal'),
    'mage_attack': ('hero_mage_attack.png', (1088, 960), M + ', casting purple lightning from her hand, holding a staff'),
    'rogue_idle': ('hero_rogue_idle.png', (832, 1216), L + ', combat stance, two curved daggers crossed'),
}
# Retoques: apaga o que saiu a mais (segunda lâmina da Guerreira, terceira mão da Maga). As coordenadas valem para as imagens escolhidas.
RETOQUES = {
    'warrior_idle': ([(395, 745), (385, 700), (500, 590), (560, 535), (600, 540), (600, 575), (470, 690), (425, 760)], 24,
                     'dark steel plate leg armor, chainmail, dark red cloth behind, painted dark fantasy art', 'sword, blade, weapon, stick, scabbard, staff, hand'),
    'mage_idle': ([(232, 372), (330, 360), (385, 410), (380, 470), (362, 520), (340, 545), (300, 520), (235, 480)], 20,
                  'long wide dark purple robe sleeve with gold trim, purple fabric folds, painted dark fantasy art', 'hand, fingers, arm, skin, staff'),
}


def partida(arquivo, tela):
    s = Image.open(SPRITES / arquivo).convert('RGBA')
    k = min((tela[0] - 50) / s.width, (tela[1] - 50) / s.height)
    s = s.resize((int(s.width * k), int(s.height * k)), Image.LANCZOS)
    b = Image.new('RGB', tela, (178, 180, 184))
    b.paste(s, ((tela[0] - s.width) // 2, tela[1] - 25 - s.height), s)
    return b


def main(modelo, saida, nomes):
    saida = pathlib.Path(saida)
    saida.mkdir(parents=True, exist_ok=True)
    base = StableDiffusionXLPipeline.from_pretrained(modelo, torch_dtype=torch.bfloat16, use_safetensors=True)
    base.scheduler = DPMSolverMultistepScheduler.from_config(base.scheduler.config, use_karras_sigmas=True)
    pose, retoque = StableDiffusionXLImg2ImgPipeline(**base.components), StableDiffusionXLInpaintPipeline(**base.components)

    def rodar(pipe, seed, **k):
        lat = pipe(**k, guidance_scale=6.5, generator=torch.Generator().manual_seed(seed), output_type='latent').images
        base.vae.to(torch.float32)  # em 16 bits o VAE do SDXL estoura e a imagem sai preta
        with torch.no_grad():
            x = base.vae.decode(lat.to(torch.float32) / base.vae.config.scaling_factor).sample[0]
        return Image.fromarray(((x / 2 + .5).clamp(0, 1) * 255).permute(1, 2, 0).byte().numpy())

    for nome in nomes or [*RETRATOS, *POSES]:
        if nome in RETRATOS:
            seed, texto = RETRATOS[nome]
            im = rodar(base, seed, prompt=texto + RETRATO, negative_prompt=SEM_RETRATO, width=1024, height=1024, num_inference_steps=24)
        else:
            arquivo, tela, texto = POSES[nome]
            im = rodar(pose, 5, prompt=f'{texto}, {CORPO}', negative_prompt=SEM_CORPO, image=partida(arquivo, tela), strength=.7, num_inference_steps=30)
            if nome in RETOQUES:
                pol, passos, texto, sem = RETOQUES[nome]
                m = Image.new('L', tela)
                ImageDraw.Draw(m).polygon(pol, fill=255)
                im = rodar(retoque, 3, prompt=texto, negative_prompt=sem, image=im, mask_image=m.filter(ImageFilter.GaussianBlur(6)),
                           strength=.95, width=tela[0], height=tela[1], num_inference_steps=passos)
        im.save(saida / f'{nome}.png')
        print(nome, flush=True)


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2], sys.argv[3:])
