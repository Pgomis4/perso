# -*- coding: utf-8 -*-
"""Fabrique les voix de Numis (voix Edge) dans voix/ : un MP3 par phrase + index.json.
Lancé par GitHub Actions à chaque nouvelle liste de phrases ; les phrases déjà faites sont gardées."""
import asyncio, json, os, sys
import edge_tts

ICI = os.path.dirname(os.path.abspath(__file__))
DOSSIER = os.path.join(ICI, "voix")
VOIX = {
    "numis": [("fr-FR-VivienneMultilingualNeural", "-6%", "+0Hz"), ("fr-FR-DeniseNeural", "-6%", "+0Hz")],
    "robert": [("fr-FR-RemyMultilingualNeural", "-8%", "-9Hz"), ("fr-FR-HenriNeural", "-8%", "-10Hz")],
    "nora": [("fr-FR-DeniseNeural", "-4%", "+2Hz"), ("fr-FR-EloiseNeural", "-6%", "+0Hz")],
}

async def creer(texte, voix, vitesse, hauteur, chemin):
    tmp = chemin + ".part"
    await edge_tts.Communicate(texte, voix, rate=vitesse, pitch=hauteur).save(tmp)
    if os.path.getsize(tmp) < 500:
        os.remove(tmp); raise RuntimeError("fichier vide")
    os.replace(tmp, chemin)

async def une(p, sem, rates):
    chemin = os.path.join(DOSSIER, p["id"] + ".mp3")
    if os.path.exists(chemin) and os.path.getsize(chemin) > 500:
        return
    async with sem:
        for essai in range(6):
            voix, vitesse, hauteur = VOIX[p["voix"]][min(essai // 3, 1)]
            try:
                await creer(p["texte"], voix, vitesse, hauteur, chemin); return
            except Exception as e:
                await asyncio.sleep(2 * (essai + 1))
        rates.append(p["id"])

async def main():
    phrases = json.load(open(os.path.join(ICI, "phrases.json"), encoding="utf-8"))["phrases"]
    os.makedirs(DOSSIER, exist_ok=True)
    sem, rates = asyncio.Semaphore(4), []
    await asyncio.gather(*(une(p, sem, rates) for p in phrases))
    ids = {p["id"] for p in phrases}
    # On retire les voix des phrases qui n'existent plus.
    for f in os.listdir(DOSSIER):
        if f.endswith(".mp3") and f[:-4] not in ids:
            os.remove(os.path.join(DOSSIER, f))
    faites = sorted(i for i in ids if os.path.exists(os.path.join(DOSSIER, i + ".mp3")))
    json.dump({"phrases": faites}, open(os.path.join(DOSSIER, "index.json"), "w"))
    print(f"{len(faites)} / {len(phrases)} phrases ; ratées : {len(rates)}")
    if rates:
        sys.exit(1)

asyncio.run(main())
