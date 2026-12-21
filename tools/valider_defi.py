#!/usr/bin/env python3
"""Valide un défi du jour avant publication.

Usage : python3 tools/valider_defi.py defis/AAAA-MM-JJ.json [--publier] [--chrome /chemin/vers/chrome]

--publier : si le défi est valide, l'ajoute (ou le remplace) dans defis/index.json.

Le défi est chargé dans le vrai simulateur (index.html) avec Chrome sans interface, puis :
  1. format et cohérence du fichier (champs, repères, matériel, niveaux);
  2. la solution idéale passe TOUS les tests et respecte le matériel fourni (tensions, nombre de contacts);
  3. un schéma vide échoue;
  4. auto-test par mutations : on retire, court-circuite ou inverse chaque composant de la solution
     idéale, un à la fois; au moins 90 % de ces erreurs doivent être détectées par les tests;
  5. la scène générique s'affiche sans erreur JavaScript;
  6. le titre n'est pas déjà utilisé (défis intégrés et défis du jour précédents).
Code de sortie 0 = publiable, 1 = à corriger (le rapport dit quoi).
"""
import asyncio, json, os, re, sys, threading, functools, http.server, socketserver

RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
KINDS = {'pb', 'ls', 'relay', 'timer', 'load', 'pot', 'es', 'sel', 'ol'}
TYPES = {'wire', 'no', 'nf', 'tno', 'tnf', 'pbno', 'pbnf', 'estop', 'sel', 'lsno', 'lsnf', 'ol', 'olh', 'coil', 'timer',
         'lamp', 'motor', 'heater', 'bulb', 'pot'}
PRESETS = {'cc24', 'ca24', 'ca120', 'l1n', 'l1l2'}


# Exigences minimales selon le niveau (1 Facile, 2 Intermédiaire, 3 Avancé, 4 Expert)
MINI = {1: {'story': 120, 'kit': 3, 'rel': 0, 'mut': 5},
        2: {'story': 160, 'kit': 5, 'rel': 1, 'mut': 10},
        3: {'story': 200, 'kit': 6, 'rel': 1, 'mut': 10},
        4: {'story': 200, 'kit': 6, 'rel': 1, 'mut': 10}}
# Niveau attendu selon le jour de la semaine (lundi = 0)
ROTATION = {0: 1, 1: 2, 2: 3, 3: 2, 4: 4, 5: 1, 6: 3}
NOMS = {1: 'Facile', 2: 'Intermédiaire', 3: 'Avancé', 4: 'Expert'}


def niveau_du_jour(date_iso):
    import datetime
    return ROTATION[datetime.date.fromisoformat(date_iso).weekday()]


def verifier_format(o):
    err = []
    for f in ('lvl', 'title', 'story', 'hint', 'secs', 'kit', 'tests', 'ideal', 'keys'):
        if f not in o:
            err.append(f'champ manquant : {f}')
    if err:
        return err
    if o['lvl'] not in (1, 2, 3, 4):
        err.append('lvl doit être 1 (Facile), 2 (Intermédiaire), 3 (Avancé) ou 4 (Expert)')
        return err
    if not 20 <= len(o['title']) + 20 <= 90:
        err.append('titre trop court ou trop long')
    mini = MINI[o['lvl']]
    if len(re.sub('<[^>]+>', '', o['story'])) < mini['story']:
        err.append(f"mise en situation trop courte (au moins {mini['story']} caractères)")
    for s in o['secs']:
        if s.get('pre') not in PRESETS:
            err.append(f"circuit {s.get('id')} : pre inconnu ({s.get('pre')})")
        if not 1 <= int(s.get('rows', 0)) <= 15:
            err.append(f"circuit {s.get('id')} : rows entre 1 et 15")
    ids = [s.get('id') for s in o['secs']]
    if len(set(ids)) != len(ids):
        err.append('id de circuit en double')
    tags = [k.get('tag') for k in o['kit']]
    if len(set(tags)) != len(tags):
        err.append('repère en double dans le matériel fourni')
    for k in o['kit']:
        if k.get('k') not in KINDS:
            err.append(f"matériel : type inconnu {k.get('k')}")
        if not re.fullmatch(r'[A-Z]{1,4}\d{0,2}', str(k.get('tag', ''))):
            err.append(f"repère invalide : {k.get('tag')}")
        if k.get('k') == 'ls' and k.get('sens', 'fc') not in ('fc', 'pres', 'niv', 'temp', 'deb'):
            err.append(f"capteur {k.get('tag')} : sens doit être fc, pres, niv, temp ou deb")
        if k.get('k') == 'load' and k.get('type') not in ('lamp', 'motor', 'heater', 'bulb', 'coil'):
            err.append(f"charge {k.get('tag')} : type invalide")
        if k.get('k') == 'timer' and (k.get('mode', 'TON') not in ('TON', 'TOF') or not 0.5 <= float(k.get('preset', 0)) <= 30):
            err.append(f"minuterie {k.get('tag')} : mode TON/TOF et délai entre 0,5 et 30 s")
    n_cmd = sum(1 for k in o['kit'] if k.get('k') in ('pb', 'ls', 'es', 'sel', 'ol', 'pot'))
    n_rel = sum(1 for k in o['kit'] if k.get('k') in ('relay', 'timer'))
    if len(o['kit']) < mini['kit'] or n_cmd < 2 or n_rel < mini['rel']:
        err.append(f"matériel trop pauvre pour ce niveau (au moins {mini['kit']} éléments, 2 commandes"
                   f" et {mini['rel']} relais ou minuterie)")
    rows = sum(int(s['rows']) for s in o['secs'])
    for it in o['ideal'].get('list', []):
        r, c, t = it[0], it[1], it[2]
        if t not in TYPES:
            err.append(f'solution idéale : type inconnu {t}')
        if not 0 <= r < rows:
            err.append(f'solution idéale : ligne {r} hors des circuits (0 à {rows - 1})')
        cs = c if isinstance(c, list) else [c]
        if any(not 0 <= x <= 7 for x in cs):
            err.append(f'solution idéale : colonne hors de 0 à 7 ({c})')
        if t != 'wire' and (len(it) < 4 or it[3].get('tag') not in tags):
            err.append(f"solution idéale : {t} sans repère du matériel fourni ({it[3].get('tag') if len(it) > 3 else '?'})")
    nex = sum(1 for q in o['tests'] for s in q.get('steps', []) if s.get('ex'))
    if len(o['tests']) < 2 or nex < 6:
        err.append('pas assez de tests (au moins 2 séquences et 6 vérifications)')
    for q in o['tests']:
        for s in q.get('steps', []):
            for t in list((s.get('ex') or {}).keys()) + [x for g in (s.get('never') or []) for x in g]:
                if t not in tags:
                    err.append(f'test « {q.get("t")} » : repère inconnu {t}')
    return err


class Serveur(socketserver.ThreadingMixIn, http.server.HTTPServer):
    daemon_threads = True


async def verifier_navigateur(o, chrome):
    from playwright.async_api import async_playwright
    class Silencieux(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a):
            pass
    handler = functools.partial(Silencieux, directory=RACINE)
    srv = Serveur(('127.0.0.1', 0), handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    url = f'http://127.0.0.1:{srv.server_address[1]}/index.html#defis'
    try:
        async with async_playwright() as p:
            b = await p.chromium.launch(executable_path=chrome, args=['--no-proxy-server'])
            pg = await b.new_page(viewport={'width': 1400, 'height': 900})
            errs = []
            pg.on('pageerror', lambda e: errs.append(str(e)))
            await pg.goto(url)
            await pg.wait_for_timeout(1500)
            res = await pg.evaluate("""(o)=>{
              const titres=DEFIS.filter(d=>!d.jour).map(d=>d.title.toLowerCase());
              o=JSON.parse(JSON.stringify(o));o.id='validation-'+Date.now();
              const sc=defiRegister(o);const r=defiSelfTest(sc);
              closeDfModal();defiLoad(sc.id);setMode('sim');
              return {r,titres};}""", o)
            await pg.wait_for_timeout(800)
            await b.close()
    finally:
        srv.shutdown()
    return res, errs


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    chrome = '/usr/bin/google-chrome'
    if '--chrome' in sys.argv:
        chrome = sys.argv[sys.argv.index('--chrome') + 1]
        args = [a for a in args if a != chrome]
    if not args:
        print(__doc__)
        return 2
    chemin = args[0]
    with open(chemin, encoding='utf-8') as f:
        o = json.load(f)
    print(f'Défi : {o.get("title")}  ({chemin})')
    err = verifier_format(o)
    if not err:
        res, perrs = asyncio.run(verifier_navigateur(o, chrome))
        r = res['r']
        if perrs:
            err += [f'erreur JavaScript : {e}' for e in perrs]
        if r['struct']:
            err += ['solution idéale : ' + re.sub('<[^>]+>', '', s) for s in r['struct']]
        if not r['ideal']:
            err += ['la solution idéale échoue : ' + s for s in r.get('idealFails', [])]
        if r['blank']:
            err.append('un schéma vide réussit les tests : les tests ne vérifient rien')
        m = r['mutants']
        print(f"Mutations détectées : {m['killed']}/{m['total']} ({r['score']:.0%})")
        if m['survivors']:
            print('  non détectées : ' + ', '.join(m['survivors']))
        if m['total'] < MINI[o['lvl']]['mut']:
            err.append(f"solution idéale trop simple pour ce niveau (moins de {MINI[o['lvl']]['mut']} mutations possibles)")
        elif r['score'] < 0.9:
            err.append('les tests ne détectent pas assez d\'erreurs (moins de 90 % des mutations) : ajoute des vérifications')
        if o['title'].lower() in res['titres']:
            err.append('ce titre existe déjà parmi les défis intégrés')
    idx = os.path.join(RACINE, 'defis', 'index.json')
    if os.path.exists(idx):
        with open(idx, encoding='utf-8') as f:
            prev = json.load(f).get('defis', [])
        base = os.path.basename(chemin)
        if any(e.get('title', '').lower() == o['title'].lower() and e.get('file') != base for e in prev):
            err.append('ce titre a déjà été publié comme défi du jour')
    md = re.fullmatch(r'(\d{4}-\d{2}-\d{2})\.json', os.path.basename(chemin))
    if md and o.get('lvl') in NOMS:
        attendu = niveau_du_jour(md.group(1))
        if o['lvl'] != attendu:
            err.append(f"niveau {o['lvl']} ({NOMS[o['lvl']]}) : ce jour-là, le défi doit être "
                       f"de niveau {attendu} ({NOMS[attendu]})")
    if err:
        print('\n❌ À CORRIGER :')
        for e in err:
            print('  - ' + e)
        return 1
    print('\n✅ Défi valide : publiable.')
    if '--publier' in sys.argv:
        base = os.path.basename(chemin)
        m = re.fullmatch(r'(\d{4}-\d{2}-\d{2})\.json', base)
        if not m or os.path.dirname(os.path.abspath(chemin)) != os.path.join(RACINE, 'defis'):
            print('❌ Pour publier, le fichier doit être defis/AAAA-MM-JJ.json')
            return 1
        data = {'defis': []}
        if os.path.exists(idx):
            with open(idx, encoding='utf-8') as f:
                data = json.load(f)
        data['defis'] = [e for e in data.get('defis', []) if e.get('date') != m.group(1)]
        data['defis'].append({'date': m.group(1), 'file': base, 'title': o['title'], 'lvl': o['lvl'],
                              'icon': o.get('icon', '🎯'), 'sum': o.get('sum', '')})
        data['defis'].sort(key=lambda e: e['date'])
        with open(idx, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=1)
            f.write('\n')
        print(f'📌 Ajouté à defis/index.json ({len(data["defis"])} défis du jour).')
    return 0


if __name__ == '__main__':
    sys.exit(main())
