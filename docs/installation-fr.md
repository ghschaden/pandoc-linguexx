---
title: "Installer LinguExx dans LibreOffice"
subtitle: "Guide pas à pas"
lang: fr
---

**LinguExx** ajoute à LibreOffice Writer un menu qui met en forme les
exemples de linguistique (langue étudiée, gloses, traduction libre), avec
des numéros qui se mettent à jour tout seuls.

Ce guide suppose que **LibreOffice est déjà installé** sur votre ordinateur
et que vous avez reçu par courriel le fichier **`linguexx-0.2.2.oxt`**.
Tout se fait avec la souris.

# Étape 1 — Enregistrer le fichier

1. Ouvrez le courriel qui contient `linguexx-0.2.2.oxt`.
2. Enregistrez la pièce jointe sur votre ordinateur, dans le dossier
   **Téléchargements** ou sur le **Bureau** (clic droit sur la pièce
   jointe, puis **Enregistrer sous…**).
3. Notez où vous l'avez mis : vous en aurez besoin à l'étape 3.

> **Attention.** Le fichier doit se terminer par **`.oxt`**. Si votre
> messagerie l'a renommé en `linguexx-0.2.2.zip`, remplacez `.zip` par
> `.oxt` (clic droit sur le fichier, puis **Renommer**).

# Étape 2 — Fermer LibreOffice

Fermez toutes les fenêtres de LibreOffice. Sous Windows, vérifiez aussi
qu'il ne reste pas d'icône LibreOffice près de l'horloge (en bas à droite) ;
si c'est le cas : clic droit, puis **Quitter**.

# Étape 3 — Installer l'extension

## Méthode A : le double-clic (la plus simple)

1. Ouvrez le dossier où vous avez enregistré le fichier.
2. **Double-cliquez** sur `linguexx-0.2.2.oxt`.
3. LibreOffice s'ouvre sur une fenêtre **Gestionnaire des extensions**.
   Si on vous demande pour qui installer l'extension, choisissez
   **Pour moi seulement** : c'est le plus simple et cela ne demande aucun
   mot de passe.
4. Si une licence s'affiche, cliquez sur **Défiler jusqu'à la fin**, puis
   sur **Accepter**.
5. LinguExx apparaît dans la liste. Cliquez sur **Fermer**.

## Méthode B : si le double-clic ne marche pas

C'est fréquent sous Linux : le fichier n'est pas encore associé à
LibreOffice.

1. Ouvrez **LibreOffice Writer** (un document texte vide).
2. Dans le menu du haut : **Outils ▸ Gestionnaire des extensions…**
   (raccourci : **Ctrl+Alt+E**).
3. Cliquez sur le bouton **Ajouter**.
4. Dans la fenêtre qui s'ouvre, allez dans le dossier où se trouve le
   fichier, cliquez sur `linguexx-0.2.2.oxt`, puis sur **Ouvrir**.
5. Choisissez **Pour moi seulement**, acceptez la licence si elle
   s'affiche, puis cliquez sur **Fermer**.

# Étape 4 — Redémarrer LibreOffice

C'est l'étape que l'on oublie le plus souvent, et sans elle **le menu
n'apparaît pas**.

1. Fermez complètement LibreOffice (toutes les fenêtres).
2. Rouvrez **LibreOffice Writer**.

Dans la barre de menus du haut (Fichier, Édition, Affichage…), vous devez
voir un nouveau menu **LinguExx**, avec ces commandes. Il n'existe que dans
Writer, pas dans Calc ni Impress :

- Composer l'exemple
- Composer l'arbre numéroté
- Composer l'arbre sans numéro
- Décomposer l'exemple
- Mise en page des exemples…

Si vous le voyez, l'installation est terminée.

# Étape 5 — Un premier essai (2 minutes)

1. Dans un document Writer vide, tapez ces trois lignes, en appuyant sur
   **Entrée** à la fin de chacune :

   ```
   Esto es un ejemplo glosado
   this is a example glossed
   'This is a glossed example.'
   ```

2. **Sélectionnez les trois lignes** avec la souris.
3. Menu **LinguExx ▸ Composer l'exemple**.

Les trois lignes deviennent un exemple numéroté (1), avec chaque mot
au-dessus de sa glose. Pour annuler : **Ctrl+Z**.

Si les numéros semblent faux après une insertion, appuyez sur **F9** :
cela recalcule les numéros.

# Si quelque chose ne va pas

| Problème | Solution |
|---|---|
| Le menu **LinguExx** n'apparaît pas | Fermez **complètement** LibreOffice et rouvrez-le (étape 4). Sous Windows, quittez aussi l'icône près de l'horloge. |
| Le double-clic ouvre un autre logiciel (archiveur, gestionnaire de fichiers…) | Utilisez la méthode B. |
| Le fichier s'appelle `.zip` | Renommez-le en `.oxt` (étape 1). |
| LinguExx n'est pas dans le Gestionnaire des extensions | Fermez LibreOffice, recommencez l'étape 3, puis redémarrez. |
| Un mot de passe administrateur est demandé | Vous avez choisi « Pour tous les utilisateurs ». Recommencez en choisissant **Pour moi seulement**. |
| Un message s'affiche en lançant une commande | Il dit en général ce qui manque (par exemple : aucune sélection). Sélectionnez d'abord les lignes. |

# Mettre à jour ou désinstaller

- **Mettre à jour** : refaites les étapes 1 à 4 avec le nouveau fichier ;
  LibreOffice propose de remplacer l'ancienne version.
- **Désinstaller** : **Outils ▸ Gestionnaire des extensions…**, cliquez sur
  **LinguExx**, puis sur **Supprimer**, et redémarrez LibreOffice.
