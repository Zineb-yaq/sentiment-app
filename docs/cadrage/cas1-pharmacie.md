# Fiche de cadrage : Ordonnances incomplètes en pharmacie

> Remplir chaque rubrique en une à trois phrases. Les rubriques marquées (obligatoire) sont vérifiées par `pytest`.

## Besoin en une phrase (obligatoire)
Signaler automatiquement au pharmacien toute ordonnance à laquelle il manque un champ obligatoire.

## Utilisateur final (obligatoire)
Le pharmacien au comptoir, qui reçoit une alerte avant de délivrer les médicaments

## Approche retenue (obligatoire)

Cocher une seule case :

- [x] Règles métier
- [ ] Machine learning
- [ ] RAG
- [ ] Modèle génératif seul

## Justification (obligatoire, citer au moins deux critères de la grille : (a) données étiquetées, (b) vérifiabilité, (c) coût par requête, (d) conséquence d'une erreur)
(a) Aucune ordonnance étiquetée n'existe au départ, mais la liste des champs obligatoires est connue. (b) Le pharmacien doit pouvoir expliquer le refus au patient en citant la règle. (d) Une ordonnance validée à tort peut avoir une conséquence grave pour la santé du patient.

## Données nécessaires et leur origine (obligatoire)
Les champs de l'ordonnance (prescripteur, date, patient, médicament, posologie, signature), saisis ou scannés au comptoir de la pharmacie.


## Métrique de succès et seuil d'acceptation (obligatoire)
Rappel d'au moins 0,99 sur les ordonnances incomplètes, mesuré sur 200 ordonnances vérifiées à la main par un pharmacien.


## Conséquence d'une erreur et validation humaine prévue (obligatoire)
Le système ne fait qu'alerter : c'est le pharmacien qui valide ou refuse chaque ordonnance avant la délivrance.


## Risques éthiques ou de confidentialité (obligatoire)
Les ordonnances contiennent des données de santé : traitement en local, aucun envoi à un service externe, accès limité au personnel de la pharmacie.

## Approche écartée et pourquoi (facultatif)

