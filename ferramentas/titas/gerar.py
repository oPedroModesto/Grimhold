"""Cria a arte bruta do Chefe Mundial (3 arenas e 3 Titãs) com o Stable Diffusion XL 1.0. Depois rode acabar.py.

Modelo: SDXL base 1.0 (licença OpenRAIL++-M), pasta no formato do diffusers.
Uso:  pip install torch diffusers transformers accelerate pillow numpy
      python gerar.py PASTA_DO_MODELO PASTA_DE_SAIDA [nome[:semente] ...]
"""
import pathlib
import sys

import torch
from diffusers import DPMSolverMultistepScheduler, StableDiffusionXLImg2ImgPipeline, StableDiffusionXLPipeline
from PIL import Image

MONSTROS = pathlib.Path(__file__).resolve().parents[2] / 'assets/sprites25d/monsters'
CENARIO = ('dark fantasy matte painting, epic colossal scale, dramatic lighting, volumetric haze, highly detailed realistic digital painting, '
           'game battle background, empty scene, wide flat stone floor in the foreground')
SEM_CENARIO = 'people, person, character, creature, monster, dragon, statue, text, watermark, signature, frame, border, blurry, lowres, anime, cartoon, bright daylight, modern'
CORPO = 'colossal titan boss, full body, plain flat gray background, dark fantasy game sprite, highly detailed realistic painted art, dark outline'
SEM_CORPO = 'scenery, landscape, ground, smoke background, text, watermark, frame, border, blurry, lowres, anime, cartoon, extra limbs, extra heads, deformed, cute, weapon'

ARENAS = {
    'arena_vorgath': (3, 'inside the crater of an enormous erupting volcano, a lake of molten lava, giant rivers of lava falling from the crater walls, '
                         'black basalt pillars, broken obsidian platform at the edge of the lava, red and orange sky full of ash, '),
    'arena_nhalgor': (4, 'summit of a ruined giant cathedral above a sea of storm clouds, broken gothic spires, colossal shattered arch, crimson and purple '
                         'storm sky with a huge blood red eclipse, falling ash and embers, cracked stone terrace, '),
    'arena_hrimgar': (5, 'frozen throne hall of a dead giant, colossal ice cavern open to a night sky with pale blue aurora, enormous icicles, '
                         'giant frozen pillars, buried ruins, cracked ice floor, cold blue light, snowstorm, '),
}
# nome: (sprite de partida, tela, semente, força, texto)
TITAS = {
    'titan_vorgath': ('magma_c', (1088, 1088), 7, .62, 'enormous molten lava colossus made of cracked black volcanic rock, glowing orange magma veins, burning core in '
                      'the chest, horned stone head with burning eyes and open flaming mouth, volcano peaks on its shoulders erupting lava'),
    'titan_nhalgor': ('ash_levi', (1152, 1088), 7, .55, 'enormous ancient black dragon standing, huge spread tattered wings with crimson membranes, long horns, open jaws '
                      'glowing with red fire, violet glowing cracks in black scales, spiked tail'),
    'titan_hrimgar': ('yeti_anc', (1088, 1088), 7, .74, 'enormous ancient frost giant king, crown of jagged ice, long frozen white beard, thick white fur mantle, '
                      'blue ice armor grown over the body, glowing pale blue eyes, massive fists covered in ice'),
}


def partida(nome, tela):
    s = Image.open(MONSTROS / f'{nome}.png').convert('RGBA')
    k = min((tela[0] - 50) / s.width, (tela[1] - 50) / s.height)
    s = s.resize((int(s.width * k), int(s.height * k)), Image.LANCZOS)
    b = Image.new('RGB', tela, (178, 180, 184))
    b.paste(s, ((tela[0] - s.width) // 2, tela[1] - 25 - s.height), s)
    return b


def main(modelo, saida, nomes):
    saida = pathlib.Path(saida)
    saida.mkdir(parents=True, exist_ok=True)
    base = StableDiffusionXLPipeline.from_pretrained(modelo, torch_dtype=torch.bfloat16, use_safetensors=True, variant='fp16')
    base.scheduler = DPMSolverMultistepScheduler.from_config(base.scheduler.config, use_karras_sigmas=True)
    pose = StableDiffusionXLImg2ImgPipeline(**base.components)

    def rodar(pipe, seed, **k):
        base.vae.to(torch.bfloat16)
        lat = pipe(**k, guidance_scale=6.5, generator=torch.Generator().manual_seed(seed), output_type='latent').images
        base.vae.to(torch.float32)  # em 16 bits o VAE do SDXL estoura e a imagem sai preta
        with torch.no_grad():
            x = base.vae.decode(lat.to(torch.float32) / base.vae.config.scaling_factor).sample[0]
        return Image.fromarray(((x / 2 + .5).clamp(0, 1) * 255).permute(1, 2, 0).byte().numpy())

    for item in nomes or [*ARENAS, *TITAS]:
        nome, _, outra = item.partition(':')
        if nome in ARENAS:
            seed, texto = ARENAS[nome]
            im = rodar(base, int(outra or seed), prompt=texto + CENARIO, negative_prompt=SEM_CENARIO, width=1216, height=832, num_inference_steps=24)
        else:
            sprite, tela, seed, forca, texto = TITAS[nome]
            im = rodar(pose, int(outra or seed), prompt=f'{texto}, {CORPO}', negative_prompt=SEM_CORPO, image=partida(sprite, tela), strength=forca, num_inference_steps=32)
        im.save(saida / f'{nome}{"_" + outra if outra else ""}.png')
        print(nome, outra, flush=True)


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2], sys.argv[3:])
