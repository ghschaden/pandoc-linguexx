# pandoc-linguexx — guide d'utilisation

Ce guide explique comment installer et utiliser les outils du projet :

| outil | à quoi il sert |
|## S'orienter et connaître l'état de validation

- [Documentation anglaise](../README.md) et [manuel PDF anglais](manual/pandoc-linguexx.pdf).
- [Extension Writer seule](manuel-extension-fr.md) : installation, utilisation et dépannage.
- [Préparer une version](publication-fr.md) : contrôles de publication et points encore ouverts.

| Composant | État et portée des vérifications |
|---|---|
| Convertisseur | Cible linguexx 1.5.1 ; tests ODT/DOCX comprenant le rendu des documents. |
| Extension Writer | Suite distincte exécutant les commandes dans Writer ; le minimum déclaré ne signifie pas que toutes les anciennes versions sont testées. |
| Complément OnlyOffice | Publié ; vérifications de bureau consignées avec 9.4 et suite Document Builder distincte. Les tests sans interface ne remplacent pas la validation dans l'application. |
| Sortie du convertisseur dans Word | L'échantillon initial a passé les contrôles Word 365 le 25 septembre 2026 ; cela ne valide pas les évolutions ultérieures du complément. |
| Complément Word | Non publié. Des vérifications antérieures ont utilisé Word sur le web. Les gloses communes ajoutées le 14 novembre 2026 n'ont **pas été testées dans Word réel**, ni sur le web ni sur le bureau. Rendu, insertion, cycles composer/décomposer et annulation sur le bureau restent à vérifier. |

---|---|
| **`linguexx2odt`** | convertit un document LaTeX contenant des exemples [linguexx](../../linguexx) en fichier LibreOffice Writer (ou Word) |
| **`LinguExx.bas`** | macro Writer qui met en forme des exemples glosés directement dans Writer, sans passer par LaTeX |
| **les compléments Word et OnlyOffice** | la même chose que la macro, dans Word et dans OnlyOffice (partie F) |

Tous sont complémentaires et produisent **le même objet** : un tableau
sans bordures, un numéro qui est un champ vivant, et les mêmes styles
nommés. On peut convertir un article depuis LaTeX puis continuer à
ajouter des exemples à la main dans Writer.

L'intérêt principal par rapport à un export PDF : **les numéros
d'exemples se renumérotent tout seuls**. Insérez un exemple au milieu du
document, appuyez sur F9, et tous les numéros suivants ainsi que tous les
renvois se mettent à jour.

---

# Partie A — le convertisseur `linguexx2odt`

## A.1 Prérequis

- **Python ≥ 3.10** et **fonttools ≥ 4.0**, installé automatiquement avec le paquet.
- **pandoc ≥ 3.6.1**, installé séparément et accessible dans le `PATH`.
  La CI exécute la suite Python complète et vérifie une installation neuve
  du wheel pour les couples Python/Pandoc **3.10/3.6.1**, **3.12/3.6.1** et
  **3.14/3.11** : minimum déclaré, référence et combinaison plus récente.
  Elle ne couvre pas tous les couples possibles ni tous les systèmes.
- **LibreOffice** pour `odt2linguexx` et l'extension Writer. Il n'est pas
  nécessaire à la conversion vers ODT/DOCX ni à `docx2linguexx`.
  Avec `pdfinfo` (Poppler), il permet de précalculer les numéros de page des
  renvois ; sinon les champs non résolus affichent `?` jusqu'à leur actualisation.
- Pour une police autre qu'une police à métrique Times, installer cette
  police et Fontconfig (`fc-match`). `kpsewhich`, facultatif, permet de
  chercher les fichiers inclus dans les chemins de recherche de TeX.

L'extension Writer seule ne nécessite ni Python, ni pandoc, ni LaTeX.

## A.2 Installation

Depuis une copie téléchargée ou clonée du dépôt, avec pipx déjà installé :

```sh
pipx install .
linguexx2odt article.tex -o article.odt
linguexx2odt article.tex --to docx -o article.docx
```

Autre possibilité : un environnement virtuel. Sous Linux ou macOS :

```sh
python3 -m venv .venv
.venv/bin/python -m pip install .
.venv/bin/linguexx2odt article.tex -o article.odt
```

Sous Windows (PowerShell) :

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install .
.\.venv\Scripts\linguexx2odt.exe article.tex -o article.odt
```

Pour développer, remplacer `pip install .` par `pip install -e .` : les
modifications du dépôt prennent alors effet sans réinstallation. Pour
exécuter les sources sous Linux ou macOS, avec les dépendances déjà
installées : `PYTHONPATH=src python3 -m linguexx2odt article.tex`.

Le format dépend de `--to`, **pas du nom du fichier de sortie**. Utiliser
`.odt` par défaut et `.docx` avec `--to docx`.
Les trois convertisseurs refusent d'écraser leur propre fichier d'entrée,
y compris par un lien symbolique ou physique. Le document est écrit dans
un fichier temporaire avant de remplacer la destination : un échec
d'écriture ne tronque pas le document existant. Une conversion réussie
peut remplacer une sortie existante sans confirmation. Les médias extraits
au retour et les fichiers de `--keep-intermediates` ne font pas partie de
ce remplacement atomique. Conserver une sauvegarde des documents modifiés.
Lire les avertissements ; `-q` les masque.

## A.3 Première conversion

```
linguexx2odt article.tex
```

produit `article.odt` à côté du fichier source. Pour choisir le nom de
sortie :

```
linguexx2odt article.tex -o version-editeur.odt
```

L'option `-v` indique ce qui a été converti :

```
linguexx2odt article.tex -v
```

```
pandoc 3.6.1
12 examples (7 with gloss tiers), 12 placed, 3 cross-references, 1 warnings
-> /home/vous/article.odt
```

## A.4 Les options

```
linguexx2odt fichier.tex [-o sortie.odt]
```

| option | effet |
|---|---|
| `-o`, `--output FICHIER` | nom du document produit (par défaut : le `.tex` avec l'extension changée) |
| `--to odt\|docx` | format de sortie (défaut : `odt`), indépendant du nom de fichier |
| `--bibliography BIB` | fichier `.bib` ; option répétable ; par défaut, bibliographies déclarées dans le document |
| `--csl STYLE` | style CSL pour les citations et la bibliographie |
| `--no-citeproc` | imprime les clés bibliographiques sans résoudre les citations |
| `--text-width CM` | largeur du bloc de texte servant au calcul des colonnes (défaut : 17, soit A4 avec marges de 2 cm) |
| `--font NOM` | police dans laquelle le document est composé, et pour laquelle les colonnes sont mesurées (défaut : Times New Roman) |
| `--font-pt PT` | corps du texte supposé pour estimer la largeur des colonnes (défaut : 12) |
| `--example-spacing CM` | espace au-dessus **et** au-dessous de chaque exemple (défaut : 0,18) |
| `--space-above CM` | espace au-dessus uniquement, prioritaire sur l'option précédente |
| `--space-below CM` | espace au-dessous uniquement |
| `--no-split` | ne pas découper un exemple trop large en bandes superposées ; le comprimer à la place |
| `--page a4\|a4-wide\|letter\|keep` | géométrie de page écrite dans le `.odt` (défaut : `a4`, ou `keep` avec `--reference-doc`) |
| `--reference-doc REF.odt` | document de référence pandoc fournissant les styles de base et la page ; donner la largeur de son bloc de texte avec `--text-width` |
| `--keep-intermediates DOSSIER` | conserve les fichiers intermédiaires, utile pour diagnostiquer |
| `-q`, `--quiet` | supprime les avertissements |
| `-v`, `--verbose` | résume ce qui a été converti |
| `--print-macro` | affiche le code de la macro Writer et s'arrête |

> **Les petites capitales sont estimées telles qu'elles sont dessinées.**
> `\lpzg{…}` et `\textsc{…}` composent des petites capitales, c'est-à-dire
> les majuscules à 80 % du corps — donc plus larges que les minuscules
> qu'elles remplacent, pour la plupart des lettres. Une colonne de gloses
> mesurée sur les minuscules serait trop étroite pour son propre contenu.

> **Important à propos de `--text-width`.** La largeur des colonnes et
> l'endroit où un exemple trop long est coupé en bandes sont calculés **au
> moment de la conversion**, puis figés. Si vous changez la géométrie de
> la page plus tard, reconvertissez depuis le `.tex` avec la bonne valeur
> plutôt que de vous battre avec le fichier existant.

## A.5 Ce que le convertisseur prend en charge

La syntaxe **lazy** de linguexx :

`\ex.` · sous-exemples `\a. \b. \c.` (deux niveaux : lettres puis chiffres
romains) · `\z.` · gloses `\gll` / `\glll` / `\gl … \endgl` · traductions
`\glt` · abréviations `\exg.` / `\ag.` / `\bg.` · `{groupes entre
accolades}` comptant pour une seule colonne · lignes de longueurs
inégales · jugements d'acceptabilité · `\label` / `\sublabel` / `\ref` /
`\pref` · `\lpzg{…}` · délimiteurs `\ExLBr` / `\ExRBr` et leurs
équivalents pour les sous-exemples · compteurs `\Exalph` / `\Exroman`
redéfinis avec `\roman`, `\alph`, etc. · annotations `\exannot{…}`.

Le corps d'un exemple se termine là où linguexx le termine : ligne vide,
`\z.`, fin d'environnement, ou accolade fermante.

Tout le reste du document — sections, prose, emphase, notes de bas de
page, citations — est converti par pandoc comme d'habitude.

### Ajouts pour linguexx 1.5

- `\CommonGloss` : les variantes `\ag.` / `\bg.` partagent une ou plusieurs
  lignes de glose. Cases vides `{}`, jugements, annotations et renvois sont
  conservés. Toutes les variantes et gloses déterminent les largeurs et
  sont découpées ensemble en bandes. Lettres et annotations se répètent,
  traduction une seule fois ; les pauses Beamer donnent l'état final.
- `\GlossMorphAlign` / `\GlossMorphAlignOff` : alignement des morphèmes sur
  `-` et `=` par tabulations mesurées. Les accolades protègent une unité ;
  tirets initiaux et tirets TeX ne sont pas des frontières. Un nombre de
  segments incompatible ou un tableau comprimé déclenche un avertissement
  et un alignement par mots. Une colonne avec alternatives ou marques de
  mouvement reste alignée par mots. Les réglages suivent les groupes et
  environnements ; dans un exemple ou sous-exemple, ils restent locaux.
- `\GlossTierLang{n}{tag}` et `\GlossTransLang{tag}` : métadonnées de langue
  des lignes et de la traduction. Un tag vide efface la déclaration. Sans
  langue de traduction explicite, seule celle de la dernière ligne de glose
  peut être héritée, jamais celle de la ligne objet.
- `\exrefcheck[words=n]` : rapport sur stderr des renvois relatifs et des
  deux bornes des intervalles, avec numéro, ligne source et premiers mots
  (six par défaut). `--quiet` le masque ; le document n'est pas modifié.
  `\TextNext`, `\pTextNext` et `\Refrange` sont aussi reconnus.
- `\let\Exalph\ExLatinAlph` : lettres latines explicites pour les sous-exemples.

### Ajouts pour linguexx 1.5.1

- Dialogues : `\a.[A:]` pose « A: » à la place de la lettre sans
  l'avancer, et un `\ref` vers cet élément imprime le numéro de l'exemple.
  Un `\z.` suivi de `\a.` dans le même exemple ne ferme que les lettres et
  ouvre une nouvelle liste à partir de a, comme le permet linguex. Les deux
  perdaient du texte.
- `\counterwithin{ExNo}{chapter}` (ou `{section}`) : exemples numérotés
  « (1.1) », « (2.1) », « (A.1) » en annexe, par des champs qui repartent à
  chaque chapitre ; le tableau A.6 dit ce que Writer et Word ne suivent pas.

Les convertisseurs inverses récupèrent les gloses communes et retirent le
remplissage morphémique sans insérer d'espaces dans les mots. Ils ne
reconstruisent ni les déclarations de langue ni le réglage morphémique.
Writer, Word et OnlyOffice disposent de la syntaxe de composition décrite
ci-dessous ; sa validation dans Word réel reste en attente.

### Citations et bibliographie

Les déclarations `\addbibresource` et `\bibliography` du document fournissent
les bibliographies à citeproc. Pour les remplacer ou choisir un style :

```sh
linguexx2odt article.tex --bibliography references.bib --csl revue.csl
```

`--bibliography` est répétable. Sans bibliographie, ou avec `--no-citeproc`,
les clés restent visibles. Une bibliographie résolue est ajoutée à la fin.
Certaines formes (`\citeauthor`, `\citealt`, `\citeyear`) deviennent
« Auteur (Année) » : pandoc ne conserve pas toutes les distinctions de
natbib/biblatex, et le convertisseur le signale.

## A.5bis Le second format : `--to docx`

```
linguexx2odt article.tex --to docx -o article.docx
```

Produit un fichier Word dont les numéros d'exemple sont des champs `SEQ`
vivants et les renvois des champs `REF` : insérer un exemple renumérote les
suivants, là aussi. La grille de gloses, les jugements, les sous-exemples,
les bandes et `\exannot` sont mis en page, avec les colonnes vérifiées sur
la géométrie rendue comme pour le `.odt`, et les mêmes styles nommés — un
utilisateur de Word peut donc remettre en forme tous les exemples depuis le
volet Styles.

Deux choses méritent d'être sues.

**Chaque champ est écrit avec sa valeur déjà correcte**, de sorte que le
document se lit juste que votre logiciel recalcule les champs à l'ouverture
ou non. Ils diffèrent sur ce point : LibreOffice recalcule, OnlyOffice 9.4
non. Le champ reste vivant dans les deux cas, ce qui est ce qui permet la
renumérotation à l'édition.

**Le fichier se lit correctement dans Word 365, LibreOffice et OnlyOffice
9.4.** Word ne propose pas de le réparer, et insérer un exemple y renumérote
les suivants, renvois compris (`WORD-TESTS-TODO.md` donne les tests). Il
est aussi validé contre les schémas ECMA-376 transitional. OnlyOffice met
un tableau en page d'après la largeur de ses cellules, là où Word et
LibreOffice suivent la grille de colonnes ; jusqu'au 26 septembre 2026, les
cellules d'un exemple en bandes ou d'un paradigme ne concordaient pas avec
la grille — invisible ailleurs, des lettres en lamelles dans OnlyOffice.
C'est corrigé, et un test y veille.

Le `.odt` reste le format de référence : c'est celui dont relèvent la macro
Writer, le document de référence et ce manuel.

## A.6 Ce qu'il ne fait pas, et le dit

Les étiquettes structurales `\exannot{…}` sont converties, dans une colonne
placée à `.75` du bloc de texte — là où `\ExAnnotColumn` les met. Une
différence assumée : linguexx laisse un exemple qui atteint la colonne sur
toute la largeur et renvoie son étiquette à la ligne suivante ; ce
convertisseur découpe l'exemple en bandes, ce qu'il fait déjà de tout
exemple trop large, pour que la colonne reste une colonne à toute longueur.
L'argument optionnel (forme orale) est abandonné.

Sauf mention contraire, le tableau ci-dessous vaut pour les deux formats.

**Cible linguexx 1.5.1.** Les gloses de droite à gauche sont exclues.
Avec une version plus récente de linguexx, vérifier les fonctions utilisées
contre ce tableau avant de se fier au résultat.

Le convertisseur signale les limites connues et les constructions non
converties qu’il détecte. Ces diagnostics ne remplacent pas la relecture
du document produit. La
plupart dégrade vers quelque chose de lisible ; le reste est supprimé, et le
tableau dit lequel :

| construction | ce qui se passe |
|---|---|
| `\ex.` dans `itemize`, `enumerate` ou une note | non converti : `\ex` est supprimé, et le texte de l'exemple reste en place, en texte ordinaire non numéroté, après un point isolé |
| étiquettes personnalisées `\ex.[(4′)]` | imprimées littéralement ; le compteur n'avance pas. Un renvoi à l'une d'elles imprime l'étiquette, comme linguexx 1.4 : « (4′) », celui d'un sous-exemple « (4′a) », et sans les parenthèses pour `\pref`. C'est du texte, pas un champ : une étiquette personnalisée n'est pas un compteur, et rien ne la renumérote |
| `\counterwithin{ExNo}{chapter}` | numérotés « (1.1) » comme linguexx 1.5.1, par des champs vivants qui repartent à chaque chapitre : dans le `.odt` la séquence montre le numéro du chapitre, dans le `.docx` un `STYLEREF n \n` et un `SEQ … \s n`, dont la valeur en cache est celle de LaTeX. Un exemple avant le premier chapitre numéroté, ou après un `\chapter*` et avant le chapitre numéroté suivant, est signalé : LaTeX poursuit le dernier numéro, « (0.1) » ou « (1.3) », et Writer repart. LibreOffice ouvrant le `.docx` ignore `SEQ \s` et compte d'un bout à l'autre ; lire plutôt le `.odt`. `\counterwithin*{ExNo}` est signalé et numéroté d'un bout à l'autre, de même qu'un `secnumdepth` qui laisse le chapitre sans numéro, où LaTeX imprime « (0.1) », « (0.2) » partout. `docx2linguexx` rend ces exemples numérotés d'un bout à l'autre, et le dit |
| flèches de déplacement `\mvto`, `\mvfrom` | les flèches ne sont pas dessinées ; les mots qu'elles marquent restent, et l'exécution le dit une fois |
| `\verb`, `\Verb`, `\lstinline` dans un exemple | imprimés comme linguexx les imprime, les espaces d'une forme étoilée en espaces visibles (␣). Leurs options (`\Verb*[formatcom=…]`, `\lstinline[basicstyle=…]`) sont abandonnées. Le `.odt` les compose dans la police du code, le `.docx` en texte ordinaire |
| `\exsource{…}` | rendu en ligne à la fin, pas aligné à droite |
| `\refrange`, `\prefrange` | résolus comme linguexx les imprime, dans le texte comme dans les exemples, avec des renvois vivants : « (3a–c) » quand l'intervalle finit sur un `\sublabel`, « (1–3a) » quand il finit sur un `\label`. Un `\rangedash` redéfini est signalé ; le tiret est demi-cadratin |
| un renvoi à un sous-sous-exemple (le niveau romain), intervalles compris | non pris en charge : imprimé sans la lettre de son sous-exemple, « (1i) » là où linguexx imprime « (1b-i) ». L'exécution avertit à chaque renvoi |
| `\Next`, `\Last`, `\NNext`, `\LLast` et leurs formes `p` | résolus par position et réécrits en renvois vivants, dans le texte comme dans les exemples -- où, comme dans linguexx, `\Last` désigne l'exemple lui-même. De même pour `\ref` et `\pref` dans un exemple ; une étiquette qu'aucun exemple ne porte s'imprime `??` et est signalée |
| `\ref`, `\cref`, `\Cref`, `\autoref`, `\nameref`, `\pageref`, `\cpageref` vers une section | champs vivants, qui impriment ce qu'imprime LaTeX : « 1.1 », « section 1.1 », « Section 2 », « subsection 1.1 », le titre de la section, la page. Les titres sont numérotés pour cela, niveaux 1 à 3 comme les numérote `article`, par une numérotation hiérarchique qui suit les déplacements ; un `\section*` reste sans numéro et n'avance rien. Cette numérotation remplace celle d'un `--reference-doc`. Une page n'est connue qu'une fois la mise en page faite : le fichier est mis en page une fois par LibreOffice et ses pages écrites dans les champs, que montre un lecteur qui ne les met pas à jour (OnlyOffice) ; sans LibreOffice ils montrent « ? », et l'exécution le dit. `\pageref` et `\cpageref` vers un exemple fonctionnent de même. Après `\appendix`, les sections sont numérotées en lettres, « A », « A.1 », dans les titres et les renvois, « Appendix A » de `\autoref` compris |
| `\cref` et `\Cref` à plusieurs étiquettes, `\crefrange`, et `\cref` vers un exemple | comme les imprime cleveref : groupés par sorte, triés, une suite de trois ou plus en intervalle -- « sections 1 to 3 and 5 », « section 1, table 1, and eq. (1) », « (1) and (2) » ; chaque numéro est son propre champ. `\cref` vers un exemple était supprimé |
| les noms qu'impriment un renvoi et une légende | dans la langue du document, comme les imprime LaTeX : ceux de cleveref dans la langue donnée à cleveref ou à la classe (pas celle de babel seule, qui les laisse anglais, comme dans LaTeX), ceux de hyperref et des légendes dans celle de babel ou de polyglossia. Mesurés pour l'anglais, le français, l'allemand, l'espagnol, l'italien, le portugais et le néerlandais (`tools/measure_names.py`) ; une autre langue imprime l'anglais, et l'exécution le dit |
| les mêmes commandes vers un tableau, une figure ou une note | champs vivants, qui impriment ce qu'imprime LaTeX : « 2 », « table 1 », « Table 2 », « fig. 1 », « Figure 1 », « footnote 1 », la légende sans son point final pour `\nameref`, la page. Les légendes sont numérotées pour cela comme LaTeX les numérote, « Table 1: A table. », par une séquence vivante pour les tableaux et une pour les figures ; une légende n'avait pas de numéro auparavant. Un renvoi à une note pointe sur son appel et montre son numéro. Une note dans un exemple est une note, dans les deux formats, comptée avec les autres ; le `.odt` la rendait à part, sous l'identifiant d'une autre note, et le `.docx` imprimait sa source |
| `enumerate`, et les mêmes commandes vers l'un de ses éléments | numérotée comme la numérote `article`, 1. / (a) / i. / A., à partir de son numéro de départ ; pandoc numérotait tous les niveaux d'un `.odt` « 1. » et y perdait le départ d'une liste, et le `.docx` avait « a. » pour « (a) ». Une liste qui nomme son propre style le garde. Un renvoi est vivant : « 3 », « item 3 », « Item 2b », « 2(b)i », la page, et pour `\nameref` le titre de la section où se trouve l'élément, comme l'imprime LaTeX. Une différence : le renvoi à un élément dont l'étiquette a des parenthèses les garde, « 2(b) » là où LaTeX imprime « 2b », « (ii) » pour le `[(i)]` du paquet enumerate là où LaTeX imprime « ii » -- c'est un champ par niveau, et aucun champ ne les ôte. Le `label=` d'`enumitem` n'est pas lu : une telle liste est numérotée comme celle d'article par défaut |
| une équation numérotée, et les mêmes commandes (et `\eqref`) vers elle | numérotée comme la numérote amsmath, son numéro à droite à côté d'elle (`LxEquation`, une tabulation centrée et une à droite) : `equation` et `multline` une fois, `align`, `gather`, `alignat`, `flalign`, `eqnarray` une fois par ligne sans `\nonumber`/`\notag`, `\tag{x}` en « (x) », sous `\numberwithin{equation}{section}` « (1.2) » et « (A.1) » ; pandoc n'écrivait aucun numéro. Un `align` à plusieurs numéros est posé une ligne par paragraphe, pour que chaque numéro soit à côté de sa ligne ; l'alignement sur `&` s'y perd. Un renvoi est du **texte**, qui imprime ce qu'imprime LaTeX -- « 1 », « (2) », « eq. (3) », « Equation (4) », « Equation 1 » -- et ne suit pas une renumérotation ; `\nameref` est le titre vivant de la section où se trouve l'équation, `\pageref` une page vivante |
| `\citet`, `\citep`, `\citealt`, `\citeauthor` | résolus par citeproc à partir du `.bib` que le document déclare, avec bibliographie finale ; à défaut de `.bib`, les clés sont imprimées |
| `\citeauthor`, `\citealt`, `\citeyear` | résolus, mais imprimés `Auteur (Année)` : pandoc n'a qu'un seul mode « auteur dans le texte » ; le nombre est signalé |
| un exemple dans un environnement inconnu de pandoc (`multicols`, …) | l'exemple est récupéré ; le balisage qui l'entoure ne l'est pas |
| `\input`, `\include`, `\includeonly` | lus et convertis avec le document, exemples et renvois compris. Un fichier est cherché dans le répertoire du document principal, comme le fait LaTeX, puis par `kpsewhich`, donc aussi dans `TEXINPUTS` et `~/texmf`. Un fichier livré par la distribution TeX (`\input{glyphtounicode}`) est de la configuration du moteur : trouvé, et pas lu. Sans `kpsewhich`, seul le répertoire du document est parcouru, et un fichier absent y est signalé et laissé de côté. Les avertissements nomment le fichier et la ligne concernés |
| `\altn`, `\altg` | non pris en charge : aucun des deux formats ne peut représenter une pile d'alternatives, et l'exécution avertit de ne pas les employer dans un document destiné à la conversion. S'ils le sont quand même, ils sont supprimés avec leurs arguments ; dans un exemple, le `.odt` les supprime et le `.docx` imprime la source LaTeX |
| `\GlossTransSide` | avertit ; converti en exemple ordinaire, traduction en dessous. Choix délibéré |
| `[phantomalign]`, `\GlossPhantomAlign` | volontairement non pris en charge, sans prise en charge prévue ; avertit ; les marques de jugement ont leur propre colonne au lieu d'une gouttière |
| `\GlossTierFont`, `\SetLeipzig`, `\DeclareJudgment` | avertissent ; les styles du document de référence et les marques littérales sont utilisés |
| `\jdg{…}` hors d'un exemple | la marque est imprimée là où elle est écrite ; linguexx la décale vers la gauche. Le texte lu à voix haute de `\jdg[…]{…}` est supprimé, là comme dans les exemples |
| `\lpzglist`, `\lpzgadd` | non pris en charge : la liste des abréviations est supprimée, et l'exécution nomme la commande. Les étiquettes `\lpzg` elles-mêmes sont converties, dans le texte, les titres, les légendes et les notes comme dans les exemples, et un titre tapé au-dessus de la liste reste, sans rien dessous ; tapez la liste à la main dans le document converti |
| `[langsci]`, l'interface `\ea … \z` | avertit ; `\ea` et `\z` sont supprimés, et le texte de l'exemple reste en texte ordinaire non numéroté |
| `\SetAltSpoken`, `\SetAnnotSpoken`, `\SetJudgmentSpoken` | ignorés — ils décrivent ce qu'un lecteur d'écran dit d'un PDF, ce qui n'a pas d'équivalent ODT |
| syntaxe gb4e `exe`/`xlist` | volontairement hors périmètre, sans prise en charge prévue ; supprimée : l'environnement disparaît avec tout son contenu, texte de l'exemple compris |
| mode `[legacy]` | hors périmètre |
| mathématiques dans un exemple | confiées à pandoc ; peuvent ne pas survivre |
| les macros propres au document dans un exemple (`\newcommand`, `\renewcommand`, `\providecommand`, `\def`, …) | développées, arguments et valeur par défaut d'un argument optionnel compris, qu'elles soient définies dans le document ou dans un fichier qu'il `\input`e. Non lus : `\NewDocumentCommand`, `\def` à paramètres délimités, et les groupes de TeX (une définition vaut pour tout le document). Un `\newcommand` sur une commande qui existe déjà est refusé, comme LaTeX le refuse, et l'exécution le signale |
| une liste ou un tableau dans un exemple (`itemize`, `tabular`, …) | non pris en charge : un tableau d'exemple ne peut pas contenir une seconde mise en page, et l'exécution avertit de ne pas l'employer dans un document destiné à la conversion. S'il l'est quand même, le `.odt` met ses éléments ou ses cellules un par ligne et le `.docx` imprime la source LaTeX |
| toute autre construction inconnue | confiée à pandoc. Ce que pandoc ne sait pas non plus convertir est supprimé de la sortie, et l'exécution nomme chaque commande ou environnement concerné, avec leur nombre. Les commandes d'espacement, de saut de page et de taille de police sont supprimées sans mot dire : elles ne composent aucun texte |
| exemples consécutifs, `.docx` seulement | séparés par un paragraphe de 1 pt dans son propre style, `LxExampleGap` : Word réunit les tableaux qui se touchent, et sans lui une suite d'exemples y devenait un seul tableau. Chaque pas entre exemples consécutifs est de 1 pt plus haut que dans le `.odt`, rien d'autre ne bouge (mesuré). Un fichier converti avant le 26 septembre 2026 garde ses tableaux accolés : reconvertissez-le. Un document qui finit sur un exemple finit aussi par ce paragraphe : l'export texte de LibreOffice tourne sans fin sur un `.docx` qui se termine par un tableau, et Word n'en écrit jamais |

Lisez les avertissements : ils désignent précisément les endroits à
reprendre à la main.

## A.7 Le chemin du retour : `docx2linguexx` et `odt2linguexx`

Un document passé par Word ou Writer, et modifié là-bas, peut revenir en
LaTeX :

```
docx2linguexx article.docx -o article.tex
odt2linguexx  article.odt  -o article.tex
PYTHONPATH=src python3 -m linguexx2odt.reverse article.docx   # depuis une copie du dépôt
```

Chaque tableau d'exemple redevient un exemple linguexx, avec ses lignes,
ses groupes entre accolades, ses jugements, ses sous-exemples (sur les
deux niveaux), sa traduction et son `\exannot`. Chaque renvoi à un exemple
redevient un `\ref` ou un `\pref` avec une étiquette. Le reste du document
passe par l'écrivain LaTeX de pandoc, dont le modèle reçoit
`\usepackage[lazy]{linguexx}`.

L'outil vaut pour les documents dont les exemples viennent de ce projet :
le convertisseur, la macro Writer, ou les compléments Word et OnlyOffice.
Il lit les styles de paragraphe qu'ils posent sur chaque cellule
(`LxExampleCell`, `LxTranslation`, …) et les champs de numéro et de
renvoi. Un exemple tapé à la main, avec des tabulations, des espaces ou un
tableau de l'auteur, n'est pas reconnu : il revient comme le texte ou le
tableau qu'en fait pandoc.

Un `.odt` est d'abord enregistré en `.docx` par LibreOffice, qui doit donc
être installé : le lecteur ODT de pandoc perd le texte de tous les renvois.

La vérification est le convertisseur lui-même. Chaque document de test, et
chaque document de la suite de tests de linguexx, est converti en `.docx`
puis ramené, et doit redonner les mêmes exemples que l'original, cellule
par cellule. Six cas sont aussi vérifiés en passant par `.odt`.

| construction | ce qui se passe |
|---|---|
| étiquettes | engendrées (`ex:1`, `ex:2a`) ; le document n'a jamais eu celles de l'auteur. Seul un exemple auquel quelque chose renvoie en reçoit une |
| `\exsource` | revient dans la traduction (`\glt`) : le convertisseur l'a placé sur la même ligne |
| texte avant un `\gll` | revient comme un premier mot entre accolades sans rien dessous, `\gll {As Cicero puts it,} magnam …` : le convertisseur l'a placé dans cette colonne. linguexx place alors la glose 1,65 pt plus à droite qu'après du texte libre (mesuré) |
| LaTeX que le convertisseur a imprimé tel quel (un `tabular` dans un exemple, `\altg` dans un `.docx`) | revient comme ce texte, échappé : c'est ce que montre le document |
| un arbre dessiné (macro Writer, compléments) | un arbre `forest`, avec `\usepackage{forest}` (et sa bibliothèque linguistics pour un `roof`) : chaque mot nu devient une feuille, `name=` et `roof` restent, une ligne `move a -> b` devient une flèche `\draw`, et `baseline` sur la racine aligne le numéro avec elle (mesuré). Une notation qui ne se lit pas, ou un déplacement entre nœuds que rien ne nomme, reste en commentaire LaTeX, avec un avertissement. Reconverti pour Writer, la macro le relit, sauf une étiquette entre accolades avec `roof` (`{…},roof` pour forest, `{…,roof}` pour la macro) et les flèches, qu'elle refuse en disant pourquoi |
| sous-exemples tapés `i.`, `ii.` au premier niveau (la macro Writer et les compléments les acceptent) | reviennent tels quels, avec `\let\Exalph\roman` dans le préambule, quand tous les paradigmes du document comptent ainsi. Le réglage de linguexx vaut pour tout le document : un document qui mêle lettres et chiffres romains au premier niveau garde les lettres, avec un avertissement |
| une marque de sous-exemple « i. » après « h. » | lue comme la neuvième lettre, pas comme un niveau inférieur : le tableau ne dit pas lequel, et linguexx imprimerait les deux pareil |
| un exemple glosé à un seul sous-exemple, sans traduction ni jugement | lu comme sans sous-exemple : rien dans le tableau ne distingue la colonne des marques d'un premier mot glosé |
| modifications suivies | lues comme acceptées, comme pandoc lit le texte |
| petites capitales dans un exemple | `\lpzg` : dans un exemple, ce sont des étiquettes de glose. Cela vaut pour les petites capitales posées à la main (un document fait dans Writer ou Word, où la macro et les compléments gardent ce qui a été tapé), pour un style de caractère de l'auteur qui les applique, et pour le style `LxLeipzig` du convertisseur, `\textsc` d'un `.docx` compris. La ponctuation aux deux bouts de petites capitales tapées reste dehors : `-pst.` revient en `-\lpzg{pst}.`. `LxLeipzig` revient tel que l'auteur l'avait écrit dans `\lpzg`. Un `\textsc` converti en `.odt` garde son propre style et revient en `\textsc`. Les petites capitales du texte courant sont celles de pandoc, `\textsc` |
| italique, gras posés à la main dans une cellule | `\textit`, `\textbf` |
| la mise en page | non relue : linguexx calcule ses propres largeurs et bandes |
| le texte courant | celui de pandoc : son modèle charge microtype et parskip, donc les paragraphes ne sont pas en retrait et une ligne qui commence par un guillemet le fait légèrement déborder |

---

# Partie B — la macro Writer `LinguExx.bas`

> Pour l'extension seule — installation sous Windows, macOS et Linux,
> utilisation, styles, dépannage — voir le manuel dédié :
> [`manuel-extension-fr.md`](manuel-extension-fr.md).

La macro sert à écrire des exemples **directement dans Writer**. Elle sait
faire deux choses que le convertisseur ne peut structurellement pas
faire :

- elle **mesure le texte dans Writer**, au lieu d’estimer la mise en page
  à partir des avances de caractères ;
- elle lit la **vraie largeur du bloc de texte** dans le style de page du
  document, au lieu de faire confiance à `--text-width`.

Elle sait aussi **dessiner des arbres syntaxiques** à partir d'une notation
entre crochets — `[DP [D le] [NP [N arbre]]]` — sous forme d'un groupe de
formes de dessin ancré dans le même tableau qu'un exemple ordinaire, donc
numéroté et aligné comme lui — ou, avec une autre commande, sans numéro du
tout. Trois commandes distinctes : *Composer l'exemple* ne dessine jamais
d'arbre, *Composer l'arbre numéroté* en dessine un ou tout un paradigme, et
*Composer l'arbre sans numéro* en dessine un seul. Les flèches de mouvement
s'écrivent en nommant deux nœuds et en ajoutant `move t -> wh` sous
l'arbre. Voir
[`manuel-extension-fr.md`](manuel-extension-fr.md) § 4.9.

Le **formatage que vous avez appliqué à la main est conservé** : petites
capitales d'une glose Leipzig, italique de la langue objet, gras,
exposants, styles de caractère. Chaque passage est de plus mesuré dans la
police dans laquelle il sera effectivement dessiné — les petites capitales
sont des capitales à 80 % du corps, donc 10 à 20 % **plus larges** que les
minuscules qu'elles remplacent : une colonne mesurée sur les minuscules
serait trop étroite et le texte y reviendrait à la ligne.

## B.1 Installation

### Méthode recommandée : l'extension

Téléchargez `linguexx-0.2.1.oxt` sur la
[dernière version publiée](https://github.com/ghschaden/pandoc-linguexx/releases/latest)
et ajoutez-la par *Outils ▸ Gestionnaire des extensions* ; ou bien,
depuis une copie du dépôt :

```
python3 tools/build_oxt.py
unopkg add dist/linguexx-0.2.1.oxt
```

Un menu **LinguExx** apparaît dans Writer : **Composer l'exemple**, les deux
commandes d'arbre, **Décomposer l'exemple** (§ B.4), et **Mise en page des
exemples…**, qui règle les retraits
de l'exemple et l'espace au-dessus et au-dessous (voir
[`manuel-extension-fr.md`](manuel-extension-fr.md), § 8). Une extension
installée ne
déclenche **aucun avertissement de sécurité**, contrairement aux macros
incorporées dans un document — c'est la seule méthode raisonnable pour
distribuer la macro à des collègues.

Pour la désinstaller : `unopkg remove net.schaden.linguexx`.

Fermez LibreOffice au préalable — `unopkg` refuse d'écrire dans un profil en
cours d'utilisation. Pour remplacer une version déjà installée, ajoutez
`-f` : `unopkg add -f dist/linguexx-0.2.1.oxt`.

### Méthode manuelle

Le code de la macro est livré avec le paquet Python :

```
linguexx2odt --print-macro > LinguExx.bas
```

Puis :

1. **Outils ▸ Macros ▸ Modifier les macros…** (l'EDI Basic s'ouvre).
2. Dans l'arborescence de gauche, dépliez **Mes macros ▸ Standard**.
3. Clic droit sur **Standard** → **Insérer ▸ Module BASIC**. Renommez-le
   `LinguExx` si vous voulez.
4. Collez tout le contenu du fichier dans la fenêtre de code, puis
   enregistrez (Ctrl+S).

La macro est maintenant disponible dans tous vos documents.

### Lui attribuer un raccourci clavier

1. **Outils ▸ Personnaliser ▸ onglet Clavier**.
2. Choisissez un raccourci libre dans la liste du haut, par exemple
   **Ctrl+Maj+E**.
3. En bas, dans **Catégorie**, dépliez **Macros LibreOffice ▸ Mes macros ▸
   Standard ▸ LinguExx**.
4. Dans **Fonction**, sélectionnez `GlossSelection` (le nom interne de
   la macro ; seule l'entrée de menu s'appelle « Composer l'exemple »).
5. Cliquez sur **Modifier**, puis sur **OK**.

## B.2 Utilisation — un exemple glosé

Tapez les lignes dans le document, **sélectionnez-les**, puis lancez la
macro :

```
Esto es un ejemplo glosado
this is a example glossed
'This is a glossed example.'
```

Résultat :

```
(1)   Esto    es   un   ejemplo   glosado
      this    is   a    example   glossed
      'This is a glossed example.'
```

Les règles de lecture de la sélection :

- **la première ligne** est la langue objet ;
- **la dernière ligne** est la traduction libre si elle commence par un
  guillemet (`'`, `"`, `‘`, `“`, `«`, `„`) ou par l'accent grave `` ` `` de
  la convention LaTeX `` `comme ceci' `` ; sinon c'est une ligne de glose
  de plus ;
- **tout ce qui est entre les deux** est une ligne de glose. Il peut y en
  avoir autant que nécessaire (morphèmes, gloses Leipzig, etc.).

Le numéro `(1)` est un champ **Séquence** nommé `NumEx` : il se
renumérote tout seul.

### Exemples non glosés

Une seule ligne suffit — c'est le cas le plus courant :

```
Un exemple simple.
```

donne `(1)  Un exemple simple.`, numéroté comme n'importe quel autre.
Le texte reste courant dans une cellule unique, il n'est pas découpé en
colonnes. Ajoutez une ligne entre guillemets en dessous et elle devient
la traduction.

### Groupes entre accolades

Pour qu'une suite de mots occupe une seule colonne, mettez-la entre
accolades — exactement comme dans linguexx :

```
Ich {habe geschlafen}
I    {have slept}
'I slept.'
```

### Jugements d'acceptabilité

Un `*`, `**`, `?`, `??`, `#`, `%` ou `!` en tête de la ligne objet est
reconnu et placé dans **sa propre colonne**, en débord à gauche :

```
*Das kleine Kind schlafen
 the little child sleep.INF
'The little child sleeps.'
```

La marque ne consomme aucune place horizontale : un exemple jugé et un
exemple non jugé commencent exactement au même endroit. C'est la
géométrie de linguexx.

## B.3 Les sous-exemples

Les paradigmes `a. … b. …` fonctionnent, glosés ou non. Sélectionnez
l'ensemble :

```
a. Esto es un ejemplo
   this is a example
   'This is an example.'
b. Otro ejemplo aqui
   another example here
   'Another example here.'
```

Résultat : les lettres dans leur propre colonne, **un seul numéro** pour
tout le paradigme, et une grille de colonnes commune.

Points à connaître :

- **Ce qui compte comme lettre** : une seule lettre ou un chiffre romain,
  suivi de `.` ou `)` — `a.`, `(b)`, `iii.`. La reconnaissance est
  volontairement étroite, pour que `Dr.` ou `no.` ne soient pas pris pour
  des lettres de sous-exemple.
- La lettre peut **précéder la ligne objet** (comme ci-dessus) ou être
  **seule sur sa ligne**.
- **Une ligne avant les lettres** est le texte qui introduit le
  paradigme — ce que linguexx place entre `\ex.` et `\a.`. Elle va sur la
  ligne du numéro, à partir de la colonne des lettres, et `a.` commence la
  suivante. Une seule ligne, et seulement devant `a.` : tout autre texte
  avant les lettres est une sélection commencée au milieu d'un exemple, et
  elle est refusée.
- **Une lettre de sous-exemple se place exactement là où commence le
  texte d'un exemple principal.** C'est la géométrie de linguexx, et c'est
  la raison pour laquelle la colonne de jugement est prélevée sur la
  colonne précédente au lieu d'être insérée après elle.
- Les items peuvent être **glosés ou non, dans le même paradigme**. Un
  item non glosé est du texte courant dans une cellule fusionnée, et non
  un mot par colonne — le découper alignerait des mots qui n'ont rien à
  voir entre eux.
- **Chaque item peut porter son propre jugement.**
- Chaque item peut avoir sa propre traduction.

### Gloses communes

Sélectionnez des variantes distinctes, chacune avec une seule ligne objet,
puis une ou plusieurs lignes `\CommonGloss` consécutives et, si nécessaire,
une traduction finale. Lancez **Composer l'exemple** :

```text
Introduction facultative
a. *Alpha {} Cappa\exannot{ANNA}
b. Beta Longer Delta\exannot{ANNB}
\CommonGloss PREMIER DEUXIÈME TROISIÈME
\CommonGloss UN DEUX TROIS
Traduction.
```

`{deux mots}` occupe une colonne ; `{}` conserve une case vide. Les lignes
courtes sont complétées à droite. Les variantes et les gloses passent
ensemble à la bande suivante ; la traduction n'apparaît qu'une fois et
n'a pas besoin de guillemets après les gloses communes. Une seule série
commune est acceptée par sélection. L'écriture de droite à gauche,
l'alignement morphémique, les déclarations de langue et les mélanges avec
des groupes ordinaires ou des arbres ne font pas partie de cette syntaxe.

**Décomposer l'exemple** restitue les lignes `\CommonGloss`, les lettres,
les cases vides et les annotations, en réunissant les bandes. Le numéro
reste le même, ainsi que les renvois qui le visent. Les tabulations ajoutées
par l'alignement morphémique du convertisseur sont retirées sans ajouter
d'espaces dans les mots ; une recomposition ordinaire aligne les mots.
Pour reconstruire un document LaTeX complet, utiliser les convertisseurs
inverses.

## B.4 Modifier un exemple composé

**Décomposer l'exemple** rend un exemple composé aux lignes dont il a été
fait, **le numéro en tête de la première** — et ce numéro est le champ
vivant auquel renvoient tous les `\ref` du document. On modifie donc un
exemple ainsi : décomposer, corriger le texte, recomposer. Même exemple,
même numéro, **mêmes renvois** — là où composer un remplaçant donnait un
numéro neuf et cassait tous les renvois qui le visaient. N'importe quelle
commande de composition reprend le texte, de sorte qu'un exemple glosé peut
revenir en arbre ou en paradigme. Voir
[`manuel-extension-fr.md`](manuel-extension-fr.md) § 5.

## B.5 Ce que la macro refuse

Elle ne devine pas quand la sélection est ambiguë :

| situation | message |
|---|---|
| rien n'est sélectionné | demande de sélectionner la ou les lignes de l'exemple |
| une lettre de sous-exemple apparaît **en cours** de sélection alors que la sélection ne commence pas par une lettre | demande de commencer à la première lettre |
| une note de bas de page dans les lignes sélectionnées, ou dans l'exemple à défaire | refuse : les lignes tapées n'ont pas de place pour une note, qui serait supprimée ; placez-la dans le texte avant ou après l'exemple |

## B.6 Annuler

Toute la construction est **une seule étape d'annulation** : un Ctrl+Z
reprend l'exemple entier, il n'est pas nécessaire de défaire ligne par
ligne.

---

# Partie C — mise en forme : tout passe par des styles

Rien n'utilise de formatage direct. Tout est un **style nommé**, ce qui
veut dire que vous pouvez remettre en forme **tous les exemples du
document d'un coup** depuis le volet Styles (**F11**, rubrique *Styles
personnalisés*).

## C.1 Les styles disponibles

### Styles de paragraphe

| style | ce qu'il gouverne |
|---|---|
| `LxExampleCell` | toutes les cellules : langue objet, gloses, numéro |
| `LxTranslation` | la ligne de traduction libre |
| `LxJudgmentCell` | la colonne des jugements (alignée à droite) |
| `LxExampleSpace` | **la hauteur des deux espaces**, au-dessus et au-dessous |
| `LxExampleSpaceAbove` | hérite du précédent ; donnez-lui une hauteur propre pour ne changer que l'espace du haut |
| `LxExampleSpaceBelow` | idem, pour l'espace du bas seulement |

### Styles de caractère

| style | ce qu'il gouverne |
|---|---|
| `LxLeipzig` | les gloses Leipzig (`\lpzg{…}`) — petites capitales |
| `LxItalic`, `LxBold`, `LxSmallCaps` | italique, gras, petites capitales |
| `LxJudgment` | la marque de jugement elle-même |

Pour changer la police de tous les exemples d'un document : modifiez
`LxExampleCell`. Pour mettre toutes les gloses Leipzig en gris :
modifiez `LxLeipzig`. Etc.

## C.2 L'espace au-dessus et au-dessous des exemples

C'est le réglage que l'on veut changer le plus souvent, et il se fait de
deux manières.

### À la conversion

```
linguexx2odt article.tex --example-spacing 0.35
linguexx2odt article.tex --space-above 0.4 --space-below 0.2
```

### Après coup, dans Writer

Ouvrez le volet **Styles** (F11) et modifiez le style de paragraphe :

| pour changer… | modifiez… |
|---|---|
| **les deux espaces à la fois** | `LxExampleSpace` |
| l'espace du **haut** seulement | `LxExampleSpaceAbove` |
| l'espace du **bas** seulement | `LxExampleSpaceBelow` |

Dans la boîte de dialogue du style, allez à l'onglet **Retraits et
espacement**, puis **Interligne : Fixe**, et donnez la hauteur voulue.

Tous les exemples du document suivent immédiatement.

> **Pourquoi *Interligne fixe* et pas « espace au-dessus du
> paragraphe » ?** L'espace est en réalité la hauteur d'une ligne de
> tableau vide placée en haut et en bas de chaque exemple. Un interligne
> fixe fixe cette hauteur **exactement** : 0 cm donne vraiment 0.
>
> On aurait préféré une marge de tableau, plus naturelle. C'est
> impossible : LibreOffice ignore l'héritage (`style:parent-style-name`)
> sur les styles de tableau, si bien qu'un espacement de tableau ne peut
> jamais être autre chose qu'un formatage direct, appliqué tableau par
> tableau. La ligne d'espacement est le seul mécanisme qui donne un vrai
> style modifiable.

Les deux styles `…Above` et `…Below` ne déclarent **rien** par
eux-mêmes : ils suivent le style parent. C'est ce qui fait qu'une seule
modification de `LxExampleSpace` déplace les deux côtés. Dès que vous
donnez une hauteur propre à l'un des deux, ce côté-là devient
indépendant.

---

# Partie D — vérifier la renumérotation

C'est l'intérêt principal du format produit. Pour le vérifier :

1. Ouvrez le `.odt` dans Writer.
2. Placez le curseur avant un exemple existant.
3. Insérez un nouveau champ de numéro : **Insertion ▸ Champ ▸ Autres
   champs… ▸ onglet Variables ▸ Séquence**, choisissez `NumEx`, puis
   **Insérer**.
4. **Outils ▸ Actualiser ▸ Champs** (ou **F9**).

Tous les numéros suivants et tous les renvois se décalent d'un cran.

En pratique, vous n'insérerez pas les champs à la main : vous utiliserez
la macro, qui pose le champ pour vous.

---

# Partie E — problèmes fréquents

### Les colonnes sont trop larges ou trop étroites (documents convertis)

Le convertisseur utilise les avances de caractères fournies avec le projet
pour les polices à métrique Times, et lit les fichiers de police pour les
autres. Ce calcul ne reproduit pas toute la mise en page du logiciel :
crénage, composition complexe et substitution de police peuvent intervenir.

1. Vérifiez que la police demandée est installée.
2. Reconvertissez avec `--font` et `--font-pt` correspondant au document.
3. Si vous utilisez `--reference-doc`, vérifiez sa police : ses styles sont
   prioritaires, mais les largeurs restent calculées pour `--font`.
4. Dans Writer, décomposez puis recomposez l'exemple pour le mesurer dans
   sa mise en page actuelle, ou ajustez les colonnes manuellement.

### Un exemple déborde de la page

Un exemple trop large est normalement découpé en **bandes superposées**,
chaque bande repartant de la marge gauche. Si vous avez utilisé
`--no-split`, il est comprimé à la place et les mots peuvent se couper
dans leur cellule. Reconvertissez sans `--no-split`, ou avec la bonne
valeur de `--text-width`.

### La langue objet n'est pas alignée avec ses gloses

Si vous avez construit un tableau à la main : Writer applique
automatiquement le style **Titre de tableau** (centré) à la première ligne
d'un nouveau tableau. Appliquez `LxExampleCell` à **toutes** les cellules.

### Les numéros affichent le mauvais chiffre

Appuyez sur **F9** (**Outils ▸ Actualiser ▸ Champs**). Les numéros sont
des champs calculés ; la valeur mémorisée dans le fichier n'est qu'un
cache.

### La macro ne fait rien / un message apparaît

Le message dit précisément ce qui manque. Les deux causes les plus
fréquentes sont une sélection vide et un paradigme de sous-exemples sélectionné à partir
du milieu. Une seule ligne est valide : elle produit un exemple non glosé.

### Les accents ou caractères spéciaux passent mal

Le fichier LaTeX doit être en **UTF-8**. C'est la seule chose que le
convertisseur suppose du codage.

---

# Partie F — les compléments Word et OnlyOffice

Deux compléments font dans Word et dans OnlyOffice ce que la macro fait dans
Writer. On sélectionne les lignes d'un exemple, et elles deviennent un
exemple numéroté à numéro vivant — le même tableau que le convertisseur,
les mêmes styles, la même séquence `NumEx`.

## F.1 Ce qu'ils font

- **Mettre en forme la sélection** (*Typeset selection*). Les lignes se
  tapent comme pour la macro : la langue objet, les gloses, une traduction
  entre guillemets en dernier ; `a.`, `b.` pour les sous-exemples ; un `*`
  ou un `?` en tête pour un jugement ; `{accolades}` pour garder des mots
  dans une colonne ; `\exannot{…}` pour une étiquette dans sa colonne.
- **Dessiner un arbre** (*Typeset tree*) : des arbres syntaxiques à partir
  de la notation à crochets, comme dans la macro — `[DP [D le] [NP [N
  arbre]]]`, `{accolades}` autour d'une étiquette qui contient des espaces,
  `, roof` pour un triangle, et `move t -> wh` sous l'arbre pour une flèche
  de mouvement entre des nœuds nommés `[DP,name=wh quoi]`. Un arbre ou un
  paradigme d'arbres (`a.`, `b.`) va dans le tableau d'exemple, sous un
  seul numéro ; *Tree, no number* en dessine un seul, là où étaient les
  crochets. C'est la commande qui décide, jamais les crochets : *Typeset
  selection* ne dessine rien. Le dessin garde sa notation en texte de
  remplacement, et *Défaire un exemple* rend donc un arbre sous forme des
  lignes tapées.
- **Insérer un renvoi** (*Insert reference…*) : la liste des exemples du
  document s'affiche ; on en choisit un, et un renvoi vivant est inséré au
  curseur, `(3)` — ou `3` avec *bare number*.
- **Défaire un exemple** (*Untypeset example*) : l'exemple où se trouve le
  curseur redevient ses lignes, avec son numéro — le même champ, celui que
  visent les renvois — en tête de la première. On corrige, on sélectionne,
  on remet en forme : même exemple, même numéro, renvois intacts.
- La mise en forme appliquée à la main passe (petites capitales, italique,
  gras, soulignement, exposants et indices, styles de caractère), et elle
  est mesurée telle qu'elle est dessinée.
- **Mise en page** (*Example layout*) règle les cinq longueurs de la boîte
  de la macro — le retrait depuis la marge, les colonnes du numéro et de la
  lettre (comme largeurs minimales), l'espace au-dessus et au-dessous — et
  les garde là où la macro les garde : les retraits comme propriétés
  personnalisées du document, sous les noms de la macro, l'espacement dans
  les styles `LxExampleSpace*`. Un document garde donc sa mise en page entre
  Writer, Word et OnlyOffice. Les retraits valent pour les exemples créés
  ensuite ; l'espacement remet en forme tous les exemples d'un coup.
- **L'exemple prend la police du document, et les colonnes sont mesurées
  pour elle.** Les polices à métrique Times, Aptos (la police par défaut
  de Word), Calibri, Arial, Cambria et Georgia ont des métriques mesurées ;
  pour une autre police, l'estimation part de Times, et le volet le signale.

## F.2 Ce qu'ils ne font pas, et le disent

| | Word | OnlyOffice |
|---|---|---|
| renumérotation après une insertion | Word pour le bureau : Ctrl+A, F9. **Word sur le web ne renumérote jamais** et n'y autorise pas un complément : le nouvel exemple est bien numéroté, et le volet dit quels numéros et renvois sont périmés | immédiate — et tous les autres champs du document sont rafraîchis avec, y compris les numéros déjà présents dans le fichier : un exemple composé dans un document converti a renuméroté les exemples et renvois du convertisseur dans OnlyOffice Desktop (vérifié le 4 octobre 2026). Document Builder 9.4, qu'utilisent les tests, ne renumérote que ce qui a été composé depuis l'ouverture ; docx2linguexx lit les champs, le LaTeX est donc juste dans tous les cas |
| arbres | la largeur d'une étiquette est estimée d'après les métriques de la police, là où la macro la mesure en la composant : dans une police non mesurée, une longue étiquette peut serrer sa voisine (le volet signale une police non mesurée) | pareil ; triangles et flèches sont faits de traits droits séparés, l'API d'OnlyOffice ne créant que des formes prédéfinies |
| une note de bas de page ou de fin dans un exemple, ou dans les lignes à composer | refusé, comme par la macro Writer : les lignes tapées n'ont pas de place pour une note, et continuer la supprimerait. Placez la note dans le texte avant ou après l'exemple | pareil |
| plusieurs exemples dans un tableau — un fichier converti avant le 26 septembre 2026 | *Untypeset* refuse ; reconvertissez le fichier (voir le `.docx`, A.6) | ne se produit pas : OnlyOffice garde les tableaux séparés |
| un document où une version antérieure du complément a écrit | son style `LxExampleCell` peut être en Times New Roman : Styles ▸ LxExampleCell ▸ Modifier ▸ la police du document | — |
| un espacement réglé, puis rendu égal | — | OnlyOffice ne sait pas rendre un style à l'héritage une fois qu'il a sa propre valeur : les deux côtés sont justes, mais ne suivent plus une modification ultérieure de `LxExampleSpace` |
| où il a tourné | Word sur le web. **Word pour le bureau n'a pas été essayé** | OnlyOffice Desktop 9.4 |

Word sur le web est lent — chaque question d'un complément est un aller-retour
réseau — et un clic peut prendre quelques secondes ; le volet désactive ses
boutons pendant que Word travaille.

## F.3 Installation

Le module OnlyOffice est publié ; le complément Word ne l'est pas encore.

**Validation Word en attente :** les gloses communes du 14 novembre 2026
n'ont pas été testées dans Word réel, ni sur le web ni sur le bureau.
Les tests automatisés utilisent une simulation de la frontière Office.js
et des contrôles OOXML ; ils ne valident pas le rendu, l'insertion, les
cycles composer/décomposer ni l'annulation dans Word. Voir la
[procédure Word](../WORD-TESTS-TODO.md#word-add-in-shared-gloss-authoring-2026-11-14).

**Word.** Le complément doit être servi en HTTPS ; pour l'instant, par un
serveur sur votre propre machine :

```
python3 tools/serve_addin.py      # https://localhost:3000, certificat créé une fois
```

Ouvrez une fois <https://localhost:3000/word/taskpane.html> et acceptez le
certificat, puis dans Word : Accueil ▸ Compléments ▸ Plus de compléments ▸
Mes compléments ▸ *Charger mon complément*, et choisissez
`addin/word/manifest.xml`. Un bouton **LinguExx ▸ Examples** apparaît dans
l'onglet Accueil. Le serveur doit tourner tant qu'on se sert du complément.

**OnlyOffice.** Téléchargez `linguexx-onlyoffice.plugin` sur la
[dernière version publiée](https://github.com/ghschaden/pandoc-linguexx/releases/latest),
ou construisez-le depuis une copie du
dépôt avec `make onlyoffice` (il arrive dans `dist/`). Dans OnlyOffice
Desktop, ouvrez le
gestionnaire de modules (*Plugin Manager*, dans l'onglet des modules
complémentaires) et installez ce fichier ; **LinguExx** apparaît dans l'onglet Modules complémentaires.
Installer une version plus récente de la même façon remplace l'ancienne
(essayé avec OnlyOffice Desktop 9.4, en Flatpak).

Le gestionnaire a besoin du réseau : il charge d'abord la boutique en
ligne d'OnlyOffice, et sans réseau il reste indéfiniment sur son
indicateur de chargement — constaté sur un Flatpak privé de réseau par une
surcharge (`flatpak override --user --share=network
org.onlyoffice.desktopeditors` le lui rend). Hors ligne, copiez plutôt le
dossier `dist/onlyoffice/{D71895BD-806D-4964-ACA4-0A531FE92454}/` dans le
dossier des extensions utilisateur d'OnlyOffice Desktop et redémarrez ;
pour la version Flatpak, c'est
`~/.var/app/org.onlyoffice.desktopeditors/data/onlyoffice/desktopeditors/sdkjs-plugins/`.

---

# Annexe — résumé des commandes

```
# convertir un article
linguexx2odt article.tex -o article.odt -v

# espacement plus aéré autour des exemples
linguexx2odt article.tex --example-spacing 0.35

# page A4 avec des marges plus étroites
linguexx2odt article.tex --page a4-wide --text-width 18

# revenir en LaTeX
docx2linguexx article.docx -o article.tex
odt2linguexx article.odt -o article.tex
```

Dans Writer : sélectionner les lignes, puis **Ctrl+Maj+E** (ou le
raccourci que vous avez choisi).
