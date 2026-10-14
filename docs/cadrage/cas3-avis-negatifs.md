# Fiche de cadrage : Priorisation des avis négatifs

> Remplir chaque rubrique en une à trois phrases. Les rubriques marquées (obligatoire) sont vérifiées par `pytest`.

## Besoin en une phrase (obligatoire)
faire remonter les avis négatifs en tête de file pour y répondre en priorité


## Utilisateur final (obligatoire)

l'équipe relation client.


## Approche retenue (obligatoire)

Cocher une seule case :

- [ ] Règles métier
- [x] Machine learning
- [ ] RAG
- [ ] Modèle génératif seul

## Justification (obligatoire, citer au moins deux critères de la grille : (a) données étiquetées, (b) vérifiabilité, (c) coût par requête, (d) conséquence d'une erreur)
(a) la note en étoiles sert d'étiquette gratuite ; (c) des milliers d'avis par jour, donc un faible coût par requête est indispensable ; (d) un avis mal classé est seulement traité plus tard

## Données nécessaires et leur origine (obligatoire)
 l'historique des avis clients avec leur note en étoiles (1-2 = négatif, 4-5 = positif), exporté depuis la plateforme d'avis.


## Métrique de succès et seuil d'acceptation (obligatoire)
 rappel d'au moins 0,90 sur la classe négative, mesuré sur un jeu de test tenu à l'écart.


## Conséquence d'une erreur et validation humaine prévue (obligatoire)
un avis mal classé est seulement traité plus tard, et l'agent peut le reclasser, ce qui alimente le réentraînement


## Risques éthiques ou de confidentialité (obligatoire)
 les avis peuvent contenir des noms ou des numéros de téléphone, à anonymiser avant l'entraînement.

## Approche écartée et pourquoi (facultatif)

