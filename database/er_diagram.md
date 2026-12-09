# Entity-Relationship (ER) Diagram & Database Design

## Mermaid ER Diagram

```mermaid
erDiagram
    USERS ||--o{ PURCHASE_ORDERS : creates
    SUPPLIERS ||--o{ PURCHASE_ORDERS : fulfills
    PURCHASE_ORDERS ||--|{ PURCHASE_ORDER_ITEMS : contains
    PRODUCTS ||--o{ PURCHASE_ORDER_ITEMS : included_in
    PRODUCTS ||--o{ INVENTORY_TRANSACTIONS : tracks
    PURCHASE_ORDERS ||--o{ SHIPMENTS : dispatched_via
    SHIPMENTS ||--|| DELIVERY_RECORDS : recorded_in

    USERS {
        int id PK
        string username UK
        string full_name
        string email UK
        string password_hash
        string role
        datetime created_at
    }

    SUPPLIERS {
        int id PK
        string supplier_code UK
        string name
        string company_name
        string contact_number
        string email
        string address
        float reliability_score
        string status
        datetime created_at
    }

    PRODUCTS {
        int id PK
        string product_code UK
        string name
        string category
        float unit_price
        int stock_quantity
        int min_stock_level
        string unit
        datetime created_at
    }

    PURCHASE_ORDERS {
        int id PK
        string po_number UK
        int supplier_id FK
        date order_date
        date expected_delivery_date
        float total_amount
        string status
        string notes
        int created_by FK
        datetime created_at
    }

    PURCHASE_ORDER_ITEMS {
        int id PK
        int purchase_order_id FK
        int product_id FK
        int quantity
        float unit_price
        float line_total
    }

    INVENTORY_TRANSACTIONS {
        int id PK
        int product_id FK
        string transaction_type
        int quantity
        string reference_type
        string reference_id
        string remarks
        datetime created_at
    }

    SHIPMENTS {
        int id PK
        string shipment_code UK
        int purchase_order_id FK
        date dispatch_date
        date expected_delivery_date
        float shipping_distance_km
        string transportation_mode
        string weather_condition
        string status
        datetime created_at
    }

    DELIVERY_RECORDS {
        int id PK
        int shipment_id FK
        date actual_delivery_date
        string delivery_status
        int delay_days
        string remarks
        datetime updated_at
    }
```

## Key Relationships

1. **Users -> Purchase Orders (1:N)**: One staff/admin user can create multiple purchase orders.
2. **Suppliers -> Purchase Orders (1:N)**: Each supplier can fulfill many purchase orders.
3. **Purchase Orders -> Purchase Order Items (1:N)**: Each purchase order contains one or more line items.
4. **Products -> Purchase Order Items (1:N)**: A product can appear across many purchase orders.
5. **Products -> Inventory Transactions (1:N)**: Every stock movement (`IN` or `OUT`) is logged against a product, enforcing non-negative stock (`stock_quantity >= 0`).
6. **Purchase Orders -> Shipments (1:N)**: Purchase orders are dispatched via tracked shipments.
7. **Shipments -> Delivery Records (1:1)**: Each shipment has one corresponding delivery outcome record (`Pending`, `On Time`, or `Delayed`) with `delay_days`.
