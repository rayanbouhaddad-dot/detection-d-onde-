# WavePicker 🌊

Interface graphique pour le picking manuel des ondes P et S sur des signaux ultrasoniques (fichiers `.txt` 2 colonnes : temps, amplitude).

## Installation

```bash
pip install -r requirements.txt
```

## Lancement

```bash
python picker.py
```

## Utilisation

1. Clique sur **Ouvrir dossier** → sélectionne ton dossier contenant les fichiers `*CH1.txt`
2. Sur le graphe :
   - **Clic gauche** → place le marqueur **P** (rouge)
   - **Clic droit** → place le marqueur **S** (bleu)
3. **Entrée** ou bouton **Suivant** → passe au fichier suivant
4. **Backspace** → revenir au fichier précédent
5. **Sauvegarder CSV** → exporte tous les picks dans un fichier `.csv`

## Format des fichiers

Les fichiers `.txt` doivent être en 2 colonnes séparées par des virgules :
```
0.0000000000e+00,7.0000000000e+00
1.0000000000e-08,7.0000000000e+00
...
```
(format généré par `convert_format.py`)

## Structure du projet

```
wavepicker/
├── picker.py          # application principale
├── requirements.txt   # dépendances
└── README.md
```
