"""Cria os modelos (arte de conceito) dos pets com o Stable Diffusion XL 1.0.

Modelo: SDXL base 1.0 (licença OpenRAIL++-M), pasta no formato do diffusers.
Uso:  pip install torch diffusers transformers accelerate pillow numpy
      python gerar.py PASTA_DO_MODELO PASTA_DE_SAIDA [nome[:semente] ...]
"""
import pathlib
import sys

import torch
from diffusers import DPMSolverMultistepScheduler, StableDiffusionXLImg2ImgPipeline, StableDiffusionXLPipeline
from PIL import Image

CORPO = ('small companion creature, single animal, full body, three-quarter side view facing right, plain flat gray background, '
         'dark fantasy game sprite, highly detailed realistic digital painting, dramatic rim light, dark outline')
SEM = ('two animals, multiple, people, scenery, landscape, ground, text, watermark, signature, frame, border, blurry, lowres, anime, cartoon, '
       'chibi, toy, plush, extra legs, extra limbs, extra heads, deformed, cropped')
# nome: (semente, texto)
PETS = {
    'raposa_brasa': (8, 'fire fox, tail engulfed in bright orange flames and flying embers, cute young red fox with fluffy fur, glowing amber eyes, standing alert, '),
    'raposa_gelo': (2, 'cute young arctic white fox with thick fluffy fur, pale blue glowing eyes, frost crystals on the tail and ears, standing alert, '),
    'raposa_sombra': (3, 'cute young black fox with silky dark fur, violet glowing eyes, faint purple runes on the fur, wisps of violet smoke from the tail, standing alert, '),
    'corvo_cinzas': (9, 'raven standing with folded wings, side view, charcoal black feathers with glowing orange ember cracks, ash and sparks rising from its back, burning orange eyes, '),
    'lobo_espectral': (5, 'young spectral wolf, translucent ghostly blue fur, glowing cyan eyes, body fading into pale blue mist at the paws and tail, standing proud, '),
    'dragao_abissal': (6, 'cute baby dragon hovering, small spread wings, dark indigo scales, glowing teal abyssal cracks and eyes, tiny horns, curled tail, '),
    'dragao_venenoso_realista': (7, 'fierce baby dragon, realistic proportions, small narrow eyes, toxic green scales, venom glands glowing acid green on the throat, green poison '
                                    'dripping from the jaws, small wings, horns, long tail, standing on four legs, '),
}
PETS['dragao_abissal_realista'] = (12, 'fierce baby dragon, realistic proportions, small narrow glowing cyan eyes, deep indigo and black scales, glowing teal abyssal '
                                    'cracks on the chest, small wings, horns, long tail, standing on four legs, ')
# nome: (modelo de partida, giro de cor, semente, força, texto). A cor muda antes, para a imagem já partir do verde.
VARIANTES = {
    'dragao_venenoso': ('dragao_abissal', -.13, 7, .55, 'cute baby poison dragon, vivid toxic green scales, acid yellow-green belly, dark green spikes, glowing yellow eyes, '
                        'green venom dripping from the mouth, toxic green vapor, '),
}


def main(modelo, saida, nomes):
    saida = pathlib.Path(saida)
    saida.mkdir(parents=True, exist_ok=True)
    base = StableDiffusionXLPipeline.from_pretrained(modelo, torch_dtype=torch.bfloat16, use_safetensors=True)
    base.scheduler = DPMSolverMultistepScheduler.from_config(base.scheduler.config, use_karras_sigmas=True)
    pose = StableDiffusionXLImg2ImgPipeline(**base.components)
    for item in nomes or PETS:
        nome, _, outra = item.partition(':')
        if nome in VARIANTES:
            origem, giro, seed, forca, texto = VARIANTES[nome]
            h, sat, v = Image.open(saida / f'{origem}.png').convert('HSV').split()
            im = Image.merge('HSV', (h.point(lambda x: int(x + giro * 255) % 256), sat, v)).convert('RGB')
            pipe, k = pose, {'image': im, 'strength': forca, 'num_inference_steps': 32}
        else:
            seed, texto = PETS[nome]
            pipe, k = base, {'width': 1024, 'height': 1024, 'num_inference_steps': 24}
        base.vae.to(torch.bfloat16)
        lat = pipe(prompt=texto + CORPO, negative_prompt=SEM, guidance_scale=6.5, **k,
                   generator=torch.Generator().manual_seed(int(outra or seed)), output_type='latent').images
        base.vae.to(torch.float32)  # em 16 bits o VAE do SDXL estoura e a imagem sai preta
        with torch.no_grad():
            x = base.vae.decode(lat.to(torch.float32) / base.vae.config.scaling_factor).sample[0]
        im = Image.fromarray(((x / 2 + .5).clamp(0, 1) * 255).permute(1, 2, 0).byte().numpy())
        im.save(saida / f'{nome}{"_" + outra if outra else ""}.png')
        print(nome, outra, flush=True)


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2], sys.argv[3:])
