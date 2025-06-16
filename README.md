# Outil de comparaison IFC-DWG

Cette application est un **outil web interactif** permettant de comparer des plans de bâtiments issus de fichiers IFC (modèles BIM) et d’images DWG (plans 2D). Elle est développée avec [Streamlit](https://streamlit.io/) et utilise `ifcopenshell`, `OpenCV` et `Pillow` pour le traitement et la visualisation.

---

## Fonctionnalités

- **Téléversement de plusieurs fichiers IFC** et extraction de tous les niveaux (storeys) du bâtiment.
- **Sélection d’un ou plusieurs niveaux** à visualiser.
- **Téléversement d’une image DWG** (au format PNG ou JPG).
- **Génération d’une image de plan 2D** à partir de la géométrie IFC pour les niveaux sélectionnés.
- **Visualisation côte à côte** du plan généré à partir de l’IFC et de l’image DWG.
- **Comparaison** des deux images et génération d’une carte thermique des différences.
- **Score de cohérence** : quantifie la similarité entre les plans IFC et DWG.

---

## Comment utiliser l’application

### 1. Installer les dépendances

Assurez-vous d’avoir Python 3.8+ puis installez les dépendances :

```sh
pip install streamlit ifcopenshell opencv-python-headless pillow numpy
```

> **Remarque :**  
> - `ifcopenshell` peut nécessiter des dépendances système supplémentaires.  
> - Utilisez `opencv-python-headless` pour éviter les problèmes d’interface graphique sur les serveurs.

---

### 2. Lancer l’application

Depuis le dossier du projet, exécutez :

```sh
streamlit run app.py
```

L’application s’ouvrira dans votre navigateur par défaut.

---

### 3. Mode d’emploi

#### **A. Téléverser les fichiers IFC**
- Dans la colonne de gauche, cliquez sur **« Upload IFC files »** et sélectionnez un ou plusieurs fichiers `.ifc`.
- L’application extrait tous les niveaux disponibles des fichiers téléversés.

#### **B. Sélectionner les niveaux et téléverser le DWG**
- Après le téléversement, sélectionnez un ou plusieurs niveaux dans la liste **« Available storeys »**.
- Téléversez le plan DWG correspondant sous forme d’image (`.png`, `.jpg` ou `.jpeg`).

#### **C. Générer l’image du plan**
- Cliquez sur **« Generate Plan Image & Visualize Both »**.
- L’application :
  - Génère une image de plan 2D à partir de la géométrie IFC pour les niveaux sélectionnés.
  - Affiche côte à côte le plan IFC et l’image DWG.

#### **D. Comparer et visualiser les différences**
- Cliquez sur **« Start Comparison »**.
- L’application :
  - Aligne l’image du plan IFC sur l’image DWG.
  - Génère des cartes thermiques mettant en évidence les différences.
  - Affiche les cartes thermiques et le **score de cohérence** (pourcentage de similarité).

---

## Aperçu de l’interface

   ![Aperçu de l'interface](assets/interface.png)


- **Colonne de gauche :**  
  - Téléversement des fichiers IFC  
  - Sélection des niveaux  
  - Téléversement de l’image DWG  
  - Génération de l’image du plan

- **Colonne de droite :**  
  - Visualisation du plan IFC et de l’image DWG  
  - Lancement de la comparaison et affichage des cartes thermiques

---

## Exemple d’utilisation

1. **Téléversez** vos fichiers `.ifc`.
   
   ![Téléversement de fichiers IFC](assets/ifc_selection.png)

2. **Sélectionnez** les niveaux souhaités.

   ![Choix du niveau](assets/storey_selection.png)

3. **Téléversez** le plan DWG sous forme d’image.

   ![Téléversement du plan](assets/storey_selection.png)

4. **Générez** et visualisez les images de plan.

   ![Génération du plan à partir de l'IFC et visualisation](assets/viz.png)


5. **Comparez** pour voir la carte thermique et le score de cohérence.

   ![Résultat de la comparaison](assets/heatmap_comp.png)


---

## Remarques

- L’outil attend le plan DWG sous forme d’image (PNG/JPG).
- La comparaison utilise un algorithme d’alignement d’images et une analyse pixel à pixel.
- Le score de cohérence est une estimation et peut varier selon la qualité et l’alignement des images.

---

## Dépannage

- Si vous rencontrez des erreurs avec `ifcopenshell`, vérifiez son installation pour votre version de Python (py3.9) et votre système.
- Le traitement peut être long pour de gros fichiers IFC.


---

## Lancer l’application

```sh
streamlit run app.py
```
- Si le navigateur ne s’ouvre pas automatiquement, allez sur [http://localhost:8501](http://localhost:8501).

---

**Bonne comparaison de vos plans BIM et CAO !**