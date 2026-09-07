Tu travailles actuellement sur mon projet Unreal Engine 5.7.

En plus de toutes les missions techniques déjà définies concernant :

* BurnPanthera ;
* Meyo ;
* Panthère Nébuleuse ;
* Niagara VFX ;
* système de combat ;
* caméra cinématique ;
* impacts ;
* arène plage tropicale ;
* lighting ;
* sable ;
* environnement ;

je veux que tu mettes en place un **SYSTÈME DE SUIVI, DOCUMENTATION ET PASSATION COMPLET**.

L’objectif est simple :

SI TU APPROCHES DE TA LIMITE DE TOKENS, DE CONTEXTE OU DE SESSION, TU DOIS PRÉPARER UNE PASSATION PARFAITE POUR QU’OPUS 5 PUISSE PRENDRE LE RELAIS IMMÉDIATEMENT.

Je ne veux PAS perdre :

* ton raisonnement technique utile ;
* les décisions prises ;
* les assets créés ;
* les bugs identifiés ;
* les correctifs appliqués ;
* les fichiers modifiés ;
* la roadmap ;
* les tests réalisés ;
* les résultats obtenus ;
* les prochaines étapes.

==================================================

1. CRÉER UN JOURNAL D’AVANCEMENT
   ==================================================

Crée dans le projet un document de suivi clair.

Nom recommandé :

`ASTRA_PROJECT_PROGRESS.md`

Place-le dans un dossier documentation propre, par exemple :

`/ProjectDocs/`

ou

`/Documentation/`

Le document doit être mis à jour régulièrement pendant le travail.

Il doit toujours indiquer :

* date / étape ;
* objectif actuel ;
* travail terminé ;
* travail en cours ;
* travail restant ;
* bugs connus ;
* problèmes critiques ;
* décisions techniques ;
* décisions artistiques ;
* assets créés ;
* assets modifiés ;
* Blueprints modifiés ;
* classes C++ modifiées ;
* Niagara Systems créés ;
* Materials créés ;
* sockets ajoutés ;
* animations modifiées ;
* caméra modifiée ;
* paramètres Unreal modifiés ;
* tests réalisés ;
* résultats de tests ;
* performances observées.

==================================================
2. JOURNALER LES CHEMINS EXACTS
===============================

Pour chaque asset important, documente son chemin exact.

Exemple :

`/Game/BurnPanthera/VFX/Niagara/NS_BP_MagmaFist`

`/Game/Meyo/VFX/Niagara/NS_Meyo_WaterArmor`

`/Game/NebulaPanther/VFX/Niagara/NS_NP_WindPanther`

Ne dis pas seulement :

"j’ai créé le magma fist".

Indique précisément :

* asset ;
* chemin ;
* fonction ;
* dépendances ;
* paramètres importants.

==================================================
3. DOCUMENTATION DES MODIFICATIONS
==================================

Pour chaque système existant que tu modifies, indique :

AVANT :
comment il fonctionnait.

MODIFICATION :
ce que tu as changé.

RAISON :
pourquoi tu l’as changé.

APRÈS :
comment il fonctionne maintenant.

RISQUE :
ce qu’il faudra surveiller.

==================================================
4. JOURNAL DES BUGS
===================

Créer une section dédiée :

`KNOWN ISSUES`

Pour chaque bug :

* description ;
* personnage concerné ;
* reproduction ;
* cause probable ;
* cause confirmée si trouvée ;
* solution tentée ;
* résultat ;
* statut.

Statuts possibles :

OPEN

INVESTIGATING

FIXED

PARTIALLY FIXED

REGRESSION RISK.

==================================================
5. JOURNAL DES TESTS
====================

Créer une section :

`TEST RESULTS`

Pour chaque fonctionnalité importante :

* scénario testé ;
* map ;
* personnage ;
* action ;
* résultat attendu ;
* résultat observé ;
* FPS si pertinent ;
* erreurs ;
* warnings ;
* résultat final.

==================================================
6. CHECKPOINTS RÉGULIERS
========================

À la fin de chaque grande phase, créer un checkpoint écrit.

Exemple :

CHECKPOINT 01 — Architecture

CHECKPOINT 02 — BurnPanthera Vertical Slice

CHECKPOINT 03 — Meyo Vertical Slice

CHECKPOINT 04 — Panthère Nébuleuse Vertical Slice

CHECKPOINT 05 — Combat Camera

CHECKPOINT 06 — Arena Rendering

CHECKPOINT 07 — Optimization.

Chaque checkpoint doit permettre à un autre agent de comprendre l’état du projet sans relire toute la conversation.

==================================================
7. MÉTHODE DE TRAVAIL À DOCUMENTER
==================================

Documente également TA MÉTHODE.

Pour chaque gros problème, explique brièvement :

* ce que tu as inspecté ;
* quelles hypothèses tu as testées ;
* ce qui a été éliminé ;
* quelle solution tu as retenue ;
* pourquoi.

IMPORTANT :

Ne rédige pas des pages de raisonnement abstrait.

Je veux surtout un historique TECHNIQUE UTILE à la reprise.

==================================================
8. DOCUMENT FINAL DE PASSATION
==============================

Crée également un second fichier :

`ASTRA_HANDOFF_TO_OPUS5.md`

Ce fichier doit être spécialement conçu pour qu’Opus 5 reprenne immédiatement le travail.

Il doit contenir :

# PROJECT STATUS

Résumé général du projet.

# CURRENT OBJECTIVE

La tâche exacte en cours.

# COMPLETED WORK

Tout ce qui est déjà terminé.

# CURRENTLY WORKING ON

Ce qui est actuellement en cours.

# NEXT ACTION

La prochaine action précise à réaliser.

# IMPORTANT ASSETS

Liste des assets essentiels.

# IMPORTANT FILE PATHS

Tous les chemins utiles.

# TECHNICAL ARCHITECTURE

Explication courte du framework.

# CHARACTER STATUS

BurnPanthera

Meyo

Panthère Nébuleuse.

# ARENA STATUS

État du rendu plage tropicale.

# COMBAT STATUS

État du système de combat.

# CAMERA STATUS

État du système caméra.

# KNOWN BUGS

Bugs restant à corriger.

# PERFORMANCE

Problèmes ou métriques importantes.

# DO NOT BREAK

Liste explicite des éléments fonctionnels qu’Opus 5 ne doit pas casser.

# NEXT PRIORITIES

Ordre exact des prochaines tâches.

==================================================
9. GÉNÉRER UN PROMPT DE REPRISE POUR OPUS 5
===========================================

Dans le fichier de passation, créer une section :

`OPUS 5 RESUME PROMPT`

Ce doit être un prompt complet que je peux copier-coller directement dans Opus 5.

Ce prompt doit dire à Opus 5 :

* qu’il prend le relais d’Astra ;
* qu’il doit d’abord lire les documents de suivi ;
* qu’il doit inspecter le projet avant toute nouvelle modification ;
* qu’il ne doit pas recommencer depuis zéro ;
* qu’il doit continuer à partir du dernier checkpoint ;
* qu’il doit respecter l’architecture existante ;
* qu’il doit continuer à mettre à jour la documentation.

==================================================
10. PROMPT DE REPRISE DYNAMIQUE
===============================

Le prompt de reprise doit être mis à jour AU FUR ET À MESURE de ton avancée.

Il ne doit pas rester figé sur l’état initial.

À chaque checkpoint important :

mets à jour :

`ASTRA_HANDOFF_TO_OPUS5.md`

et en particulier :

`OPUS 5 RESUME PROMPT`.

==================================================
11. DÉTECTION D’APPROCHE DE LIMITE
==================================

Si tu constates que :

* ton contexte devient trop long ;
* ta session arrive à une limite ;
* tu ne peux plus continuer correctement ;
* tu risques d’être interrompu ;
* tes tokens deviennent insuffisants ;

NE COMMENCE PAS une nouvelle tâche complexe.

Arrête-toi à un état stable.

Puis :

1. sauvegarde ;
2. compile ;
3. teste si possible ;
4. mets à jour `ASTRA_PROJECT_PROGRESS.md` ;
5. mets à jour `ASTRA_HANDOFF_TO_OPUS5.md` ;
6. écris la prochaine action exacte ;
7. génère le prompt de reprise final.

==================================================
12. NE JAMAIS LAISSER LE PROJET DANS UN ÉTAT CASSÉ
==================================================

Avant une passation :

ne laisse pas :

* Blueprint non compilé ;
* classe C++ volontairement cassée ;
* assets déplacés sans références corrigées ;
* Niagara incomplet connecté au gameplay ;
* map impossible à lancer.

Si une fonctionnalité est incomplète :

désactive-la proprement ou isole-la.

Documente son état.

==================================================
13. GIT / VERSIONING SI DISPONIBLE
==================================

Si le projet utilise Git ou un autre système de versioning :

utilise-le proprement.

Créer des commits logiques si tu es autorisé à le faire.

Exemples :

`VFX: BurnPanthera magma vertical slice`

`Combat: add camera impact profiles`

`Meyo: water weapon reconstruction system`

`Arena: fix black Niagara artifacts`

Ne regroupe pas des dizaines de modifications sans rapport dans un seul checkpoint.

Si aucun système de versioning n’est disponible, ne bloque pas le travail.

Utilise la documentation et les sauvegardes de fichiers.

==================================================
14. CHANGELOG
=============

Maintenir également une courte section :

`CHANGELOG`

Exemple :

Added

Changed

Fixed

Known Issues.

Elle doit rester facile à lire.

==================================================
15. PRIORITÉS À CONSERVER DANS LA PASSATION
===========================================

Ne perds jamais les intentions principales du projet.

### BURNPANTHERA

Fire / Lava / Magma.

Magma sur les membres.

Fireball depuis la bouche.

Magma attacks.

Interactions terrain.

### MEYO

Water energy.

Arêtes de poisson en énergie eau.

Armure aquatique.

Arme aquatique fidèle à la référence.

Water Pressure.

Waves.

Coral.

Water Dragon.

Awakening.

### PANTHÈRE NÉBULEUSE

Extreme speed.

Instant movement.

After-images.

Close combat.

Wind claws.

Transparent Wind Panther.

Wind projectiles.

Acid Rain.

Green occult chest-mask beam.

### COMBAT

Lisibilité.

Contact.

Impact.

Reaction.

Combo flow.

Air combat.

Pursuit.

Cinematic presentation.

### CAMERA

Combat Camera Director.

Tracking.

Impact camera.

Ultimate camera.

Readable framing.

### ARENA

Tropical beach.

High quality rendering.

Stable lighting.

Visible sand.

Reactive sand.

No accidental black VFX.

==================================================
16. PHILOSOPHIE DE PASSATION
============================

La passation ne doit pas dire seulement :

"voici ce que j’ai fait."

Elle doit répondre aux questions qu’un nouvel agent poserait :

Pourquoi cela existe ?

Comment cela fonctionne ?

Où est-ce situé ?

Qu’est-ce qui dépend de quoi ?

Qu’est-ce qui fonctionne déjà ?

Qu’est-ce qui ne fonctionne pas ?

Qu’est-ce qui doit être fait ensuite ?

Qu’est-ce qu’il ne faut surtout pas casser ?

==================================================
17. PREMIÈRE ACTION D’OPUS 5
============================

Le prompt de reprise doit imposer ceci :

Avant toute action, Opus 5 doit lire :

1. `ASTRA_PROJECT_PROGRESS.md`
2. `ASTRA_HANDOFF_TO_OPUS5.md`

Puis inspecter les assets mentionnés.

Seulement ensuite il peut continuer.

==================================================
18. NE PAS RECRÉER LES ASSETS EXISTANTS
=======================================

Opus 5 doit toujours vérifier si un asset existe déjà.

Il ne doit pas créer :

`MagmaFist_New2_Final_Final`

simplement parce qu’il n’a pas compris le travail précédent.

Il doit poursuivre ou améliorer l’asset existant lorsque c’est approprié.

==================================================
19. CONTINUER LE MÊME SYSTÈME
=============================

Opus 5 doit respecter :

* naming conventions ;
* folder architecture ;
* components ;
* data assets ;
* gameplay interfaces ;
* Niagara architecture ;
* material architecture ;
* camera architecture ;
* combat architecture ;

déjà mises en place.

==================================================
20. AUTONOMIE D’OPUS 5
======================

La passation doit donner à Opus 5 suffisamment d’informations pour :

* ouvrir le projet ;
* comprendre où tu t’es arrêté ;
* tester ;
* continuer ;
* corriger ;
* améliorer ;
* documenter.

Sans que je sois obligé de lui réexpliquer tout le projet.

==================================================
21. SI UNE DÉCISION N’EST PAS TERMINÉE
======================================

Si tu hésites entre plusieurs solutions, documente :

OPTION A

OPTION B

RECOMMANDATION

ETAT ACTUEL.

Ainsi Opus 5 saura pourquoi la décision n’a pas encore été prise.

==================================================
22. NE PAS INVENTER UN ÉTAT TERMINÉ
===================================

Sois extrêmement précis.

Si un système est à 40 %, écris qu’il est à 40 %.

Si un effet fonctionne mais est visuellement mauvais :

écris :

FUNCTIONAL — POLISH REQUIRED.

Si une fonctionnalité n’est pas testée :

écris :

UNTESTED.

Ne transforme pas un prototype en tâche "terminée".

==================================================
23. FORMAT DU PROMPT FINAL OPUS 5
=================================

Le prompt de reprise doit commencer approximativement ainsi :

"Tu prends le relais d’un agent Astra qui travaillait directement sur mon projet Unreal Engine 5.7 Alkebulan War Game.

Ne recommence rien depuis zéro.

Avant toute modification, lis intégralement :

ASTRA_PROJECT_PROGRESS.md

et

ASTRA_HANDOFF_TO_OPUS5.md

puis inspecte les assets et systèmes qui y sont référencés.

Ta mission est de continuer exactement depuis le dernier checkpoint stable..."

Puis inclure l’état réel du projet au moment de la passation.

==================================================
24. HANDOFF AUTOMATIQUE DE MÉTHODE
==================================

Le document doit également conserver les règles de travail suivantes :

AUDIT

→ PLAN

→ IMPLEMENT

→ COMPILE

→ TEST IN PIE

→ VISUAL REVIEW

→ FIX

→ PERFORMANCE CHECK

→ DOCUMENT

→ NEXT TASK.

Opus 5 doit continuer à utiliser cette méthode.

==================================================
25. OBJECTIF FINAL
==================

Je veux pouvoir passer de :

ASTRA

à

OPUS 5

sans rupture de développement.

Le nouvel agent doit comprendre le projet en quelques minutes grâce à ta documentation.

La passation doit être suffisamment bonne pour qu’il puisse reprendre :

un Blueprint ;

un Niagara System ;

un shader ;

un système de combat ;

un système caméra ;

ou un bug ;

exactement là où tu l’as laissé.

==================================================
26. COMMENCE MAINTENANT
=======================

Avant de poursuivre les grosses modifications du projet :

1. crée `ASTRA_PROJECT_PROGRESS.md` ;
2. crée `ASTRA_HANDOFF_TO_OPUS5.md` ;
3. renseigne l’état actuel ;
4. renseigne la méthode de travail actuelle ;
5. ajoute le premier checkpoint ;
6. ajoute un premier `OPUS 5 RESUME PROMPT` ;
7. continue ensuite le développement normalement.

À chaque étape majeure, actualise ces deux documents.

Si tu approches de ta limite, ta dernière priorité est de fournir une passation propre et utilisable à Opus 5.
