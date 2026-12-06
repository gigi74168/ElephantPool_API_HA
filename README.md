# ElephantPool pour Home Assistant

<img src="custom_components/elephantpool/brand/icon.png" alt="Logo de l’intégration ElephantPool" width="96" height="96">

Cette intégration personnalisée ajoute un agent **Assist** et une entité **AI Task**. Une même configuration utilise une clé API ElephantPool et un modèle choisi dans la liste renvoyée par le fournisseur. Les deux entités utilisent le modèle sélectionné.

**État du projet.** Cette version de développement cible Home Assistant **2026.12.0**. L’accès à la référence ElephantPool est bloqué dans l’environnement de développement. Le client suppose une API compatible OpenAI à `https://api.elephantpool.ai/v1`, avec `GET /models` et `POST /chat/completions`. L’adresse et le contrat doivent être confirmés avant publication. [Documentation API ElephantPool](https://elephantpool.ai/kb/call-the-api)

## Installation via HACS

Lorsque les fichiers seront sur la branche par défaut du dépôt GitHub, dans Home Assistant 2026.12.0 ou ultérieur avec HACS installé :

1. Ouvrez **HACS → ⋮ → Dépôts personnalisés**.
2. Ajoutez `https://github.com/gigi74168/ElephantPool_API_HA` dans la catégorie **Intégration**.
3. Téléchargez **ElephantPool**, puis redémarrez Home Assistant.
4. Dans **Paramètres → Appareils et services → Ajouter une intégration**, sélectionnez **ElephantPool**.
5. Saisissez votre clé API, puis sélectionnez un modèle. Activez le contrôle de Home Assistant si le modèle sait appeler des outils et que vous souhaitez utiliser les entités exposées à Assist.

## Utilisation

- **Assist** permet de choisir l’agent ElephantPool dans **Paramètres → Assistants vocaux**. Le même agent peut être ciblé par l’action `conversation.process`.
- **Automatisations et scripts** peuvent utiliser l’entité ElephantPool avec l’action `ai_task.generate_data`. Le modèle doit prendre en charge les schémas JSON pour les sorties structurées et les entrées visuelles pour les images jointes.
- **Changement de modèle ou de clé** via **Appareils et services → ElephantPool → ⋮ → Reconfigurer**. Laissez la clé vide pour conserver la clé actuelle.

Assist transmet les demandes et le contexte de conversation au fournisseur. Si vous activez le contrôle, les résultats des outils Home Assistant peuvent également être transmis pour produire la réponse.

## Captures d’écran

Captures réalisées dans Home Assistant 2026.12.0 avec un modèle de démonstration et une API simulée.

![Page de l’intégration ElephantPool](docs/images/integration.png)

![Entités Assist et AI Task ajoutées par ElephantPool](docs/images/entities.png)
