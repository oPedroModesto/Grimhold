"""Cria a arte bruta dos cenários das 7 zonas com o Stable Diffusion XL 1.0. Depois rode acabar.py.

São duas passadas. A primeira pinta a paisagem. A segunda põe um piso embaixo dela (o chão da Catedral, na cor da
paisagem) e repinta tudo junto, para os heróis terem onde pisar.
Os textos foram ajustados entre uma zona e outra: rodar de novo dá imagens parecidas com as do jogo, não idênticas.

Modelo: SDXL base 1.0 (pasta no formato do diffusers) com o LoRA SDXL-Lightning de 8 passos, da ByteDance. Os dois têm licença OpenRAIL++-M.
Uso:  pip install torch diffusers "transformers<5" accelerate peft pillow
      python gerar.py PASTA_DO_MODELO sdxl_lightning_8step_lora.safetensors PASTA_DE_SAIDA [nome[:semente] ...]
"""
import pathlib
import sys

import numpy as np
import torch
from diffusers import EulerDiscreteScheduler, StableDiffusionXLImg2ImgPipeline, StableDiffusionXLPipeline
from PIL import Image

TELA = (1472, 704)
CATEDRAL = pathlib.Path(__file__).resolve().parents[2] / 'assets/sprites25d/bg_cathedral.jpg'
HORIZONTE = .66  # altura em que o piso começa
ESTILO = ('dark fantasy matte painting, game battle background, highly detailed realistic digital painting, dramatic moody lighting, volumetric haze, '
          'deserted empty scenery')
# nome: (semente, texto)
CENARIOS = {
    'forest': (1, 'haunted dark forest at night, enormous twisted dead trees with gnarled roots on both sides, clearing with a flat dirt path, '
                  'huge emerald green full moon behind the branches, green mist, glowing mushrooms, '),
    'catacombs': (2, 'vast underground catacombs, low vaulted stone ceiling, piles of human skulls between the pillars, '
                     'bright pale blue ghost flames, '),
    'swamp': (1, 'pestilent toxic swamp, drowned rotten mangrove trees with hanging moss, bubbling glowing yellow-green water pools, '
                 'crooked witch hut on stilts far away, sickly yellow fog, '),
    'citadel': (1, 'black obsidian volcanic fortress, towering jagged battlements and gate, rivers of lava, giant profane forge with chains and anvils, '
                   'orange glow, smoke and embers, '),
    'glacier': (1, 'frozen mountain peaks at night, cold blue moonlight, sharp icy summits, teal aurora borealis in the dark sky, giant ice crystals, blizzard, '),
    'abyss': (1, 'colossal empty black stone throne with tall spikes in the center, behind it a giant swirling violet black hole vortex '
                 'in a starry cosmic void, shattered floating rocks, purple crystals, '),
    'sanctuary': (1, 'celestial ruined temple of fallen gods above golden clouds, broken colossal white marble columns with gold ornaments, '
                     'giant toppled stone halo, divine golden sun rays at dusk, '),
}

# nome: (força da segunda passada, quanto a paisagem sobe, cor do piso, texto do piso)
PISOS = {
    'forest': (.62, .1, (62, 84, 66), 'flat ancient mossy flagstone path with dirt and roots in the foreground, '),
    'catacombs': (.66, .0, (58, 66, 78), 'empty flat cracked flagstone floor covered in grey ash in the foreground, piles of skulls along the walls, blue ghost flames, '),
    'swamp': (.66, .1, (92, 92, 48), 'flat old muddy stone causeway with puddles and moss in the foreground, '),
    'citadel': (.62, .05, (54, 42, 42), 'flat black obsidian stone courtyard with glowing lava cracks in the foreground, '),
    'glacier': (.74, .05, (84, 112, 146), 'flat ground of deep soft snow drifts at night with few icy stones in the foreground, '),
    'abyss': (.62, .1, (84, 62, 112), 'flat cracked dark stone platform with glowing violet runes in the foreground, '),
    'sanctuary': (.62, .12, (170, 142, 100), 'flat cracked white marble floor with golden inlays in the foreground, '),
}


def com_piso(im, sobe, cor):
    w, h = TELA
    a = np.asarray(im).astype(np.float32)
    d = round(sobe * h)
    a = np.concatenate([a[d:], np.repeat(a[-1:], d, 0)]) if d else a
    chao = Image.open(CATEDRAL).convert('L')
    chao = chao.crop((0, round(chao.height * .68), chao.width, chao.height)).resize((w, h - round(HORIZONTE * h)), Image.LANCZOS)
    luz = np.asarray(chao).astype(np.float32)
    luz = (luz / luz.mean()) ** .8
    piso = np.zeros_like(a)
    piso[h - luz.shape[0]:] = luz[..., None] * np.array(cor, np.float32)
    y = np.arange(h)[:, None, None] / h
    k = np.clip((y - HORIZONTE - .01) / .05, 0, 1)
    return Image.fromarray((a * (1 - k) + piso * k).clip(0, 255).astype(np.uint8))


def main(modelo, lora, saida, nomes):
    saida = pathlib.Path(saida)
    saida.mkdir(parents=True, exist_ok=True)
    pipe = StableDiffusionXLPipeline.from_pretrained(modelo, torch_dtype=torch.bfloat16, use_safetensors=True, variant='fp16')
    pipe.load_lora_weights(lora)
    pipe.fuse_lora()
    pipe.scheduler = EulerDiscreteScheduler.from_config(pipe.scheduler.config, timestep_spacing='trailing')
    repinta = StableDiffusionXLImg2ImgPipeline(**pipe.components)

    def rodar(qual, seed, **k):
        pipe.vae.to(torch.bfloat16)
        lat = qual(**k, guidance_scale=0, generator=torch.Generator().manual_seed(seed), output_type='latent').images
        pipe.vae.to(torch.float32)  # em 16 bits o VAE do SDXL estoura e a imagem sai preta
        with torch.no_grad():
            x = pipe.vae.decode(lat.to(torch.float32) / pipe.vae.config.scaling_factor).sample[0]
        return Image.fromarray(((x / 2 + .5).clamp(0, 1) * 255).permute(1, 2, 0).byte().numpy())

    for item in nomes or CENARIOS:
        nome, _, outra = item.partition(':')
        seed, texto = CENARIOS[nome]
        seed = int(outra or seed)
        fim = f'{nome}{"_" + outra if outra else ""}.png'
        paisagem = saida / f'paisagem_{fim}'
        if not paisagem.exists():
            rodar(pipe, seed, prompt=texto + ESTILO, width=TELA[0], height=TELA[1], num_inference_steps=8).save(paisagem)
        forca, sobe, cor, piso = PISOS[nome]
        rodar(repinta, seed, prompt=piso + texto + ESTILO, image=com_piso(Image.open(paisagem).convert('RGB'), sobe, cor),
              strength=forca, num_inference_steps=10).save(saida / fim)
        print(nome, outra, flush=True)


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4:])
