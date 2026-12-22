# AgriMind AI Architecture (current repository)

This document describes what exists today. Dotted/empty future folders are intentional preparation only; they do not contain implemented features.

## Current project tree

```text
AgriMind-AI/
+-- backend/
¦   +-- apps/
¦   ¦   +-- __init__.py
¦   ¦   +-- core/
¦   ¦       +-- __init__.py
¦   ¦       +-- admin.py
¦   ¦       +-- api_urls.py
¦   ¦       +-- apps.py
¦   ¦       +-- migrations/
¦   ¦       ¦   +-- __init__.py
¦   ¦       ¦   +-- 0001_initial.py
¦   ¦       +-- models.py
¦   ¦       +-- serializers.py
¦   ¦       +-- tests.py
¦   ¦       +-- views.py
¦   +-- config/
¦   ¦   +-- __init__.py
¦   ¦   +-- asgi.py
¦   ¦   +-- settings.py
¦   ¦   +-- urls.py
¦   ¦   +-- wsgi.py
¦   +-- db.sqlite3
¦   +-- manage.py
+-- frontend/
¦   +-- mobile/                 # Empty; Flutter SDK unavailable
¦   +-- web/
¦       +-- public/
¦       +-- src/
¦       ¦   +-- assets/         # Vite starter assets
¦       ¦   +-- App.css
¦       ¦   +-- App.jsx         # Vite starter, not ERP UI
¦       ¦   +-- index.css
¦       ¦   +-- main.jsx
¦       +-- index.html
¦       +-- package.json
¦       +-- vite.config.js
+-- ai_engine/                  # Reserved for later phases; no AI code
¦   +-- crop_recommendation/
¦   +-- disease_detection/
¦   +-- farming_chatbot/
¦   +-- fertilizer_recommendation/
¦   +-- market_price_prediction/
¦   +-- smart_irrigation/
¦   +-- yield_prediction/
+-- dataset/                    # Empty
+-- documentation/
¦   +-- ARCHITECTURE.md
+-- tests/                      # General test folder; current Django tests are in core/tests.py
+-- README.md
```

## Request flow

```mermaid
flowchart LR
    Client[React web starter<br/>ERP screens pending] -->|HTTP /api/v1/| Routes[Django URL router]
    Routes --> Viewsets[DRF viewsets<br/>IsAuthenticated]
    Viewsets --> Serializers[DRF serializers<br/>field and FK validation]
    Serializers --> Models[Django ORM models]
    Models --> DB[(SQLite db.sqlite3)]
    Admin[Django admin] --> Models
    Auth[Custom User + Django auth] --> Viewsets
```

The API currently requires authentication. It does not yet enforce role permissions or filter business querysets by owner; those are the next security stage.

## Data relationships

```mermaid
erDiagram
    USER ||--o| FARMER : profile
    USER ||--o{ FARM : owns
    USER o|--o{ FARM : manages
    FARM ||--o{ FIELD : contains
    FIELD ||--o{ CROP_CYCLE : tracks
    CROP ||--o{ CROP_CYCLE : planted_as
    FIELD ||--o{ SOIL_TEST : tested_by
    USER ||--o{ SUPPLIER : owns
    USER ||--o{ INVENTORY_ITEM : owns
    SUPPLIER o|--o{ INVENTORY_ITEM : supplies
    FARM ||--o{ EMPLOYEE : employs
    CROP_CYCLE ||--o{ HARVEST : produces
    HARVEST ||--o{ SALE : sold_through
    USER ||--o{ FINANCE_RECORD : records
    FARM o|--o{ FINANCE_RECORD : applies_to
```

## API routing map

The root URL config mounts the core router under `/api/v1/`. Resources: users (read-only current profile), farmers, farms, fields, crops, crop cycles, soil tests, inventory, suppliers, employees, harvests, sales, and finance. Model viewsets provide standard CRUD for business resources. Pagination is set to 25 items per page.
