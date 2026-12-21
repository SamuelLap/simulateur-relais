# Simulateur de schémas à relais

Simulateur interactif de schémas à relais (diagramme en échelle) pour la formation en électricité (CFPPA).

- Symboles : contacts NO/NF, boutons-poussoirs, arrêt d'urgence, sélecteurs, fins de course, surcharges, relais temporisés (TON/TOF), bobines, voyants, moteur, chauffage, éclairage.
- Circuit de commande et circuit de puissance séparés, références croisées, noms de lignes.
- Fonctionne sur ordinateur, tablette et téléphone, même sans Internet une fois installé.

## Installer l'application

- **Android (Chrome)** : ouvrir la page, puis le bouton « 📲 Installer » ou le menu ⋮ → *Installer l'application*.
- **iPhone / iPad (Safari)** : ouvrir la page, puis Partager → *Sur l'écran d'accueil*.
- **Ordinateur (Chrome / Edge)** : icône d'installation à droite de la barre d'adresse.

## Mettre à jour

Remplacer `index.html` dans le dépôt. Les appareils reçoivent la nouvelle version à la prochaine ouverture avec Internet.

## Publier une nouvelle version

Dans `index.html`, augmenter `VERSION` et ajouter une entrée en tête de `CHANGELOG`. Les utilisateurs voient un avis des nouveautés une seule fois, à la première ouverture après la mise à jour. Augmenter aussi le nom du cache dans `sw.js` (`simrelais-vN`).

## Défi du jour

Chaque jour, un nouveau défi est ajouté (Facile le lundi et le samedi, Intermédiaire le mardi et le jeudi, Avancé le mercredi et le dimanche, Expert le vendredi). Les défis passés restent dans la banque de l'app. Il est ajouté dans `defis/` par une tâche planifiée :
- `defis/AAAA-MM-JJ.json` : le défi; `defis/index.json` : la liste affichée dans l'app.
- `tools/GENERER_DEFI.md` : format et règles de création.
- `tools/valider_defi.py defis/AAAA-MM-JJ.json [--publier]` : charge le défi dans le simulateur (Chrome sans
  interface), vérifie que la solution idéale réussit tous les tests, qu'un schéma vide échoue et qu'au moins
  90 % des erreurs injectées sont détectées; `--publier` l'ajoute à l'index s'il est valide.

Les rappels sont gérés dans l'app (☰ Menu → Rappel du défi du jour), sans serveur : synchronisation
périodique du service worker sur Android et ordinateur (Chrome, Edge) avec l'app installée, et bandeau
dans l'app sur tous les appareils.
