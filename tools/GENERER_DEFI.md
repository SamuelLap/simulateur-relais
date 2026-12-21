# Générer le défi du jour

Ce guide décrit comment créer, valider et publier **un nouveau défi par jour** pour l'onglet
🎯 Mises en situation du simulateur (https://samuellap.github.io/simulateur-relais/).
Il est suivi par la tâche planifiée quotidienne, mais un humain peut aussi l'utiliser.

Public : élèves du CFPPA (Rivière-du-Loup), DEP 5295 Électricité et DEP 5388 Électromécanique
de systèmes automatisés. Langue : **français du Québec**, clair, vouvoiement interdit (on tutoie),
termes du métier (contacteur, relais de surcharge, fin de course, sélecteur, minuterie TON/TOF).

## Procédure (dans l'ordre)

1. `git pull` dans le dépôt `SamuelLap/simulateur-relais`.
2. Date du jour **à l'heure de Montréal** : `TZ=America/Toronto date +%F` → `AAAA-MM-JJ`.
   Si `defis/AAAA-MM-JJ.json` existe déjà et figure dans `defis/index.json`, il n'y a rien à faire : arrête-toi.
3. Lis `defis/index.json` (titres déjà publiés) et la liste des défis intégrés (titres dans `index.html`,
   tableau `DEFIS`) : le nouveau défi doit porter sur une **situation différente**.
4. Écris `defis/AAAA-MM-JJ.json` en suivant le format ci-dessous.
5. Valide : `python3 tools/valider_defi.py defis/AAAA-MM-JJ.json`
   (il faut `pip install playwright --break-system-packages` et Chrome à `/usr/bin/google-chrome`,
   sinon `python3 -m playwright install chromium` et `--chrome` vers ce Chrome).
   Corrige le fichier et recommence tant que le rapport n'affiche pas « ✅ Défi valide » (5 essais au maximum;
   si tu n'y arrives pas, change de situation plutôt que d'affaiblir les tests).
6. Publie : `python3 tools/valider_defi.py defis/AAAA-MM-JJ.json --publier` (ajoute l'entrée à `defis/index.json`).
7. Vérifie le diff (`git diff --stat`, pas de secrets), puis commit et push :
   ```
   git add defis/
   git -c user.name=SamuelLap -c user.email=79119188+SamuelLap@users.noreply.github.com \
       commit -m "Défi du jour AAAA-MM-JJ : <titre>"
   git push origin main
   ```
   Ne modifie **aucun autre fichier** que `defis/AAAA-MM-JJ.json` et `defis/index.json`.
8. Si le défi n'a pas pu être validé : ne publie rien. Un jour sans défi vaut mieux qu'un défi faux.

## Exigences de contenu

- **Niveau selon le jour de la semaine** (le validateur l'exige) :

  | Jour | lun | mar | mer | jeu | ven | sam | dim |
  |---|---|---|---|---|---|---|---|
  | `lvl` | 1 Facile | 2 Intermédiaire | 3 Avancé | 2 Intermédiaire | 4 Expert | 1 Facile | 3 Avancé |

  Trouve le jour avec `TZ=America/Toronto date +%u` (1 = lundi … 7 = dimanche).
- **Ampleur selon le niveau** :
  - **Facile** : 3 à 5 éléments, 1 ou 2 lignes, logique simple (série/parallèle, NO/NF, un maintien au plus). Pas de minuterie.
  - **Intermédiaire** : 5 à 8 éléments, au moins 1 relais (maintien, voyants, verrouillage simple, une minuterie possible).
  - **Avancé / Expert** : voir « Matériel riche » ci-dessous; Expert combine plusieurs relais et minuteries en séquence.
- **Situation réelle** et plausible (industrie, bâtiment, agricole, garage, transport…). Idées :
  monte-charge à 2 étages, porte de chambre froide avec alarme de porte ouverte, compresseur avec
  pressostat et démarrage retardé, convoyeur avec détecteur de bourrage, pompe double en alternance
  manuelle, chauffage avec thermostat et ventilateur de post-refroidissement, poinçonneuse à deux mains
  et protecteur, cuve à remplissage/chauffage/vidange, tapis de lavage d'auto, scie avec frein,
  ascenseur de garage, système d'éclairage de stationnement avec minuterie de sécurité…
- **Matériel riche** (Avancé et Expert) : 6 à 12 éléments, plusieurs commandes, au moins un relais ou une minuterie;
  n'hésite pas à utiliser 2–4 relais, des minuteries TON/TOF, un arrêt d'urgence, un sélecteur,
  un relais de surcharge. Tout doit servir dans la solution idéale.
- **Capteurs** : utilise des capteurs physiques à deux fils (pressostat, flotte, thermostat, débit) quand la
  situation s'y prête. Dis toujours dans `desc` et dans `story` ce que veut dire « actionné »
  (ex. « PS1 actionné = pression ≥ 120 psi », « FS1 actionné = réservoir plein »). Dans les tests, on les
  actionne avec `"ls"` comme une fin de course.
- **Surcharge** : le contact `ol` se place **après la bobine**, du côté du neutre (X2 / 0 V) :
  `[r,5,"coil",…]`, `[r,6,"ol",…]`, `[r,7,"wire"]`. Jamais avant la bobine (la vérification le refuse).
- **Boutons-poussoirs** : le numéro est au choix de l'élève et ils n'ont pas de description sur le schéma.
  Dans `story`, `hint` et les messages des tests, désigne-les par **leur fonction et leur couleur**
  (« le bouton vert Marche », « le bouton rouge Arrêt »), jamais par PB1/PB2. `desc` dans `kit` est court
  (« Marche », « Arrêt ») : c'est l'étiquette sous le bouton de l'image. Bouton rouge = contact NF
  seulement dans la solution idéale; bouton vert = contact NO.
- **Sécurité** quand c'est réaliste : arrêt d'urgence et Arrêt en série avant le maintien, la machine ne
  redémarre jamais toute seule, verrouillages électriques entre sens opposés.
- **Tensions** : commande en 24 V c.a. (`ca24`) ou 24 V c.c. (`cc24`); puissance en 120 V c.a. (`ca120`,
  `l1n`) ou 240 V (`l1l2`). Bobines et voyants 24 V dans la commande; moteurs et chauffage dans la puissance.
- **Mise en situation** (`story`) : 3 à 6 phrases, précises et testables, avec les éléments importants en `<b>`.
  Tout ce qui est écrit doit être vérifié par un test, et tout ce qui est testé doit être écrit.
- **Indice** (`hint`) : 1 à 2 phrases qui guident sans donner la solution (préciser ce qu'« actionné » veut dire).
- **Points clés** (`keys`) : 3 ou 4 explications de la solution idéale, en HTML court.
- **Questions** (`qs`) : 1 à 3 paires [question, réponse] avec des calculs justes (I = P ÷ V, etc.).

## Format du fichier (JSON)

```jsonc
{
  "lvl": 4,                       // 1 = Facile, 2 = Intermédiaire, 3 = Avancé, 4 = Expert (selon le jour)
  "icon": "🥣",                    // un émoji
  "title": "Le malaxeur à cycle automatique",
  "sum": "Résumé d'une ligne.",
  "story": "Texte HTML…",
  "hint": "Texte HTML…",
  "secs": [                       // circuits (sources), dans l'ordre, de haut en bas
    {"id": "C", "pre": "ca24", "rows": 6, "name": "Commande 24 V c.a."},
    {"id": "P", "pre": "ca120", "rows": 1, "name": "Puissance 120 V c.a."}
  ],
  "kit": [ /* matériel fourni, voir ci-dessous */ ],
  "tests": [ /* séquences de vérification, voir ci-dessous */ ],
  "ideal": {"list": [ /* cases */ ], "links": ["r,k", …]},
  "keys": ["…"],
  "qs": [["question", "réponse"]]
}
```

### Matériel fourni (`kit`) — un objet par appareil physique, repère unique en majuscules

| `k` | Exemple | Contacts disponibles dans la palette |
|---|---|---|
| `pb` | `{"k":"pb","tag":"PB1","desc":"Marche"}` (option `"ret":"maintenu"` = bouton à accrochage) | 1 NO (`pbno`) + 1 NF (`pbnf`) |
| `ls` | `{"k":"ls","tag":"LS1","desc":"Porte (actionné = fermée)"}` (option `"ret":"ressort"`) | 1 NO (`lsno`) + 1 NF (`lsnf`) |
| `ls` capteur | `{"k":"ls","sens":"pres","tag":"PS1","desc":"Pression ≥ 120 psi"}` — `sens` : `pres` (pressostat, repère PS), `niv` (flotte, FS), `temp` (thermostat, TS), `deb` (débit, FLS); `fc` = fin de course (défaut) | 1 NO + 1 NF, actionné par le bas; dans `ideal`, ajoute `"sens"` dans les props (`[r,c,"lsnf",{"tag":"PS1","desc":"…","sens":"pres"}]`) |
| `es` | `{"k":"es","tag":"AU1","desc":"Arrêt d'urgence"}` | 2 blocs NF (`estop`) |
| `sel` | `{"k":"sel","tag":"SS1","desc":"Mode","pos":{"1":"Manuel","2":"Auto"}}` | 2 contacts fermés en pos. 1, 2 en pos. 2 (`sel` avec `"pos":1` ou `2`) |
| `ol` | `{"k":"ol","tag":"OL1","desc":"Surcharge du moteur"}` | 1 contact NF (`ol`) + 1 élément thermique (`olh`, dans la puissance) |
| `relay` | `{"k":"relay","tag":"KM1","desc":"Contacteur","V":24,"dc":false}` | 1 bobine (`coil`), 4 contacts au total (`no`/`nf`) |
| `timer` | `{"k":"timer","tag":"TR1","desc":"Délai","preset":5,"mode":"TON"}` (`TON` ou `TOF`) | 1 bobine (`timer`), 4 contacts (`tno`/`tnf`) |
| `load` | `{"k":"load","type":"motor","tag":"M1","desc":"Pompe","p":{"P":750,"Vn":120}}` | la charge elle-même |

Types de `load` : `lamp` (voyant 24 V, `"p":{"Vn":24,"color":"V"}` — couleurs `R` rouge, `V` vert, `J` jaune,
`A` ambre, `B` bleu, `Bl` blanc), `bulb` (ampoule, `P`, `Vn`), `motor` (`P`, `Vn`), `heater` (`P`, `Vn`),
`coil` (électrovanne ou sirène 24 V, `"p":{"Vn":24}`). Un moteur c.c. : ajoute `"dc": true` dans `p`.

États pendant la simulation : un bouton est enfoncé ou non; un fin de course est **actionné** ou non
(dis clairement dans `desc` ce que veut dire « actionné »); l'AU est enfoncé (ses NF s'ouvrent);
le sélecteur est en position 1 ou 2; l'OL est déclenché (son NF s'ouvre).
TON : le contact temporisé change d'état `preset` s après que la bobine est alimentée, et revient tout de suite
quand elle ne l'est plus. TOF : il change tout de suite, et revient `preset` s après la coupure de la bobine.

### Solution idéale (`ideal`)

Grille de 8 colonnes (0 à 7) et d'autant de lignes que la somme des `rows` des circuits (la ligne 0 est la
première du premier circuit). Chaque case est `[ligne, colonne, type, {props}]`, ou `[ligne, [col1, col2], "wire"]`
pour un fil sur plusieurs cases. Convention de mise en page :
- contacts à gauche (colonnes 0 à 4), **bobines et minuteries en colonne 5**, autres charges en **colonne 6**,
  fils pour compléter jusqu'à la colonne 7 (le rail de droite est raccordé automatiquement);
- chaque ligne est raccordée au rail de gauche en colonne 0 : une case vide en colonne 0 n'est pas reliée;
- `props` : au minimum `{"tag":"…"}`; ajoute `desc`, et pour les charges `Vn`, `P`, `color`, pour les
  minuteries `mode`, `preset`, `Vn`, pour les sélecteurs `pos`.

Branches parallèles (`links`) : `"r,k"` relie le **nœud** k de la ligne r au nœud k de la ligne r+1.
Le nœud k est la jonction à gauche de la colonne k (nœud 0 = rail gauche, nœud 8 = rail droit).
Exemple de maintien en parallèle sur un bouton Marche placé en colonne 1 de la ligne 0 :
`[1, 1, "no", {"tag":"KM1"}]` avec `"links": ["0,1", "0,2"]`.
Pour une branche plus bas, enchaîne les liens (`"1,2"` relie la ligne 1 à la ligne 2, etc.).

La solution idéale doit être **la plus simple qui respecte tout** (pas de contact inutile), et propre
(maintien en parallèle seulement sur le bouton, sécurités en série avant le maintien).

### Tests (`tests`)

Chaque séquence part d'un circuit sous tension, tous les relais au repos, rien d'enfoncé ni d'actionné.

```jsonc
{"t": "Cycle complet", "steps": [
  {"m": "Ce qui se passe (affiché à l'élève)", "do": {…}, "wait": 2.5, "ex": {…}, "never": [["KM1","KM2"]]}
]}
```
- `do` (actions, appliquées avant le calcul) : `"press": "PB1"` ou `["PB1","PB2"]`, `"release": …`,
  `"ls": {"LS1": true}`, `"es": {"AU1": true}`, `"sel": {"SS1": 2}`, `"ol": {"OL1": true}`,
  `"pw": {"C": false}` (coupe le circuit d'id C), `"power": false` (sectionneur principal), `"pot": {"POT1": 1}`.
- `wait` : secondes à laisser passer (minuteries). Ajoute une marge de 0,3 s autour des délais
  (ex. 5,3 s pour vérifier qu'un TON de 5 s a terminé, 4,5 s pour vérifier qu'il n'a pas terminé).
- `ex` : état attendu des charges et bobines par repère (`true` en marche/allumée, `false` arrêtée);
  pour une lampe en série : `{"min":0.35,"max":0.65}` (fraction de sa tension nominale).
- `never` : groupes qui ne doivent jamais être en marche en même temps; pour des **bobines** (relais), même
  un instant est refusé (c'est ce qui rend les verrouillages obligatoires).
- `m` vide (`""`) pour une étape de préparation sans message.

Couvre : le repos, chaque fonction de la mise en situation, chaque condition d'arrêt, le « ne redémarre pas tout
seul », les verrouillages, et les délais (avant ET après). Le validateur exige qu'au moins **90 %** des erreurs
injectées dans la solution idéale (composant retiré, court-circuité ou inversé) fassent échouer un test.

## Exemple complet

Voir `defis/2026-12-21.json` (malaxeur à cycle automatique) : relais de cycle avec maintien,
deux minuteries TON en cascade, électrovanne, arrêt d'urgence, trois séquences de tests.
