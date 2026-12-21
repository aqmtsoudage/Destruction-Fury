# 14. Passation obligatoire entre agents (mémoire du projet)

À lire au début de chaque mission avec [AGENTS.md](../../AGENTS.md) : le protocole est identique à la section 14 d'origine. Dans le protocole, « ce fichier » désigne les règles communes AGENTS.md et le présent guide. Les sections numérotées renvoient à l'index d'AGENTS.md.

## 14. Passation obligatoire entre agents (mémoire du projet)

Le dépôt GitHub est la référence commune et vérifiable. Une conversation Claude, un Projet ChatGPT, une session Codex ou une mémoire locale ne constitue pas un état partagé. Le code de la révision effectivement intégrée fait foi pour l'état du jeu ; ce fichier fixe les règles, `log.md` retrace les changements, les audits et les PR conservent les preuves et les travaux en cours. Ne présume jamais qu'un autre agent a reçu le contexte de ta conversation.

### A. Avant toute intervention

1. Vérifie le dépôt, la branche, le SHA de départ, l'état des fichiers locaux (le cas échéant), les dernières modifications de `main` et les PR ouvertes qui peuvent toucher ton sujet. Ne supprime ni n'écrase le travail non intégré d'un autre agent.
2. Lis **ce fichier en entier**, puis `log.md`, `README.md`, les audits et les documents techniques pertinents pour la tâche. Pour Blender, applique également les modules de `tools/blender/PROMPTS.md` indiqués plus haut. Une ancienne note peut être dépassée : compare-la au code et aux commits récents.
3. Identifie précisément l'objectif, les contraintes déjà décidées, le périmètre (Godot / Web / les deux, plateformes, modes et niveaux de qualité concernés), ce qui est terminé et ce qui reste à faire. Si l'historique ou le code contredit une décision importante, signale le conflit au propriétaire avant de choisir une direction irréversible.
4. Travaille sur une branche dédiée, avec une seule mission par PR. Vérifie si une PR ou une branche traite déjà le même sujet. Si le travail doit être repris, poursuis la branche existante autorisée au lieu de recommencer ou de dupliquer sa correction.

### B. Pendant l'intervention

- Préserve les décisions techniques et graphiques déjà validées. Tout nouveau choix durable doit être consigné avec sa raison, les alternatives écartées et les conséquences ; mets à jour la documentation technique ou les règles pertinentes quand elles changent, au lieu de laisser l'information uniquement dans le chat.
- Conserve le lien avec les problèmes précédents : référence d'audit, issue, PR, commit ou entrée du journal. Un résultat simplement proposé n'est pas une décision validée ; un changement sur une branche n'est pas livré sur `main`.
- Évite les conflits entre agents : limite tes modifications aux fichiers nécessaires, inspecte les diffs avant de commiter, vérifie les changements de `main` et applique les règles de fusion des sections 5 et 12. Ne force pas le push de `main` et ne réécris pas l'historique partagé.
- Pour toute modification de code, applique la section 13 : complète `log.md` dans le même commit. Pour les modifications de documentation qui changent les règles ou la mémoire du projet, consigne aussi leur objet dans le journal.
- Toute correction importante doit inclure un test reproductible ou expliquer précisément pourquoi elle n'a pas pu être testée. Quand un résultat est visuel, fournir les captures avant/après si disponibles. Pour un bilan de performances, préciser configuration, scène, qualité, matériel et protocole afin de ne pas confondre des mesures incompatibles.

### C. Avant de terminer ou de transmettre à un autre agent

Inscris une entrée de reprise dans `log.md` (elle peut compléter l'entrée de modification du même commit), et reporte les points utiles dans la description de la PR :

- **Mission / agent / date** : objectif et périmètre convenus.
- **État Git** : branche, SHA de départ, référence du commit de travail ou PR, statut exact (brouillon, prêt, fusionné, abandonné) ; si le travail n'est pas intégré, dire où le retrouver.
- **Travail accompli** : fichiers et fonctions touchés, comportement avant/après, raisons et décisions durables.
- **Validation** : commandes et scénarios exécutés, résultats chiffrés ou captures si pertinents, tests en échec et tests non effectués séparément.
- **Points ouverts** : limites, régressions possibles, essais infructueux à ne pas répéter, dépendances ou décisions attendues.
- **Prochaine action** : une étape concrète pour reprendre exactement au bon endroit, sans deviner ce que l'agent précédent voulait faire.

Avant de livrer, compare le diff de la PR à la demande, vérifie les liens et la cohérence du journal, puis indique franchement ce qui reste non vérifié. Au moment d'une fusion autorisée, actualise la base et re-vérifie la portée du diff ; ne fusionne ni une autre mission ni une modification imprévue. Si une session est interrompue, conserve les avancées sur sa branche et la dernière entrée de reprise dès que possible ; n'annonce jamais que la mission est terminée sans preuve. La reprise suivante doit pouvoir se faire à partir du dépôt seul.

### D. Récupérer une mémoire de conversation (Claude, ChatGPT ou autre)

Lorsqu'une ancienne conversation contient une connaissance absente du dépôt, ne copie pas tout le chat. Extrais les faits utiles : décisions validées, motivations, contraintes, références de fichiers, essais déjà faits et problèmes ouverts. Vérifie-les à la révision courante, date-les et distingue confirmé, hypothèse et proposition. Intègre ensuite chaque information durable à la documentation concernée et ajoute une entrée dans `log.md` avec sa provenance. Ne publie jamais de données personnelles, jetons, secrets, pièces privées ni liens privés de conversation dans le dépôt public. En cas de doute, laisse la décision ouverte plutôt que d'inventer une validation.
