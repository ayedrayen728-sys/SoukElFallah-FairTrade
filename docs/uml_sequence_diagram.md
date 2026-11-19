
```mermaid
sequenceDiagram
    actor Agriculteur
    participant API as Django REST API
    participant JWT as JWT Authentication
    participant RBAC as RBAC Permissions
    participant Serializer
    participant DB as PostgreSQL

    Agriculteur->>API: POST /api/v1/lots/
    API->>JWT: Vérifier le token JWT
    JWT-->>API: Token valide
    API->>RBAC: Vérifier le rôle et les permissions
    RBAC-->>API: Accès autorisé
    API->>Serializer: Valider les données du lot
    Serializer-->>API: Données valides
    API->>DB: Enregistrer le lot
    DB-->>API: Lot créé
    API-->>Agriculteur: HTTP 201 Created + données du lot
```
