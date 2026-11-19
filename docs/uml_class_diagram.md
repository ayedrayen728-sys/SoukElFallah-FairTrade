
classDiagram
    AbstractUser <|-- StakeholderUser

    StakeholderUser "1" --> "0..*" WarehouseLot : owner
    CooperativeUnit "1" --> "0..*" WarehouseLot : coop
    WarehouseLot "1" --> "0..*" TelemetryReading : readings
    WarehouseLot "1" --> "0..*" AnomalyEvent : anomalies

    class StakeholderUser {
        +role
        +governorate
        +wallet_address
        +preferred_dialect
    }

    class CooperativeUnit {
        +UUID id
        +name
        +governorate
        +max_retention_days
        +contract_address
        +created_at
    }

    class WarehouseLot {
        +coop
        +owner
        +lot_code
        +product
        +quantity_kg
        +harvest_date
        +farm_gate_price
    }

    class TelemetryReading {
        +lot
        +timestamp
        +metric_type
        +value
        +ingestion_protocol
    }

    class AnomalyEvent {
        +lot
        +detected_at
        +anomaly_type
        +severity
        +isolation_forest_score
    }
