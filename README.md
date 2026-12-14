# Courier Management System

A courier booking, payment, tracking, and delivery management application built using **Frappe Framework v16**.

The application allows customers to book shipments, make payments, generate QR-code shipping labels, and track deliveries. Delivery agents scan parcels at different stages, while administrators manage hubs, agents, shipping rates, and courier operations.

## Project Demonstrations

Explore the application through these video demonstrations:

- **[Quick Overview – 1 Minute](https://youtu.be/6CbwqqmuoEs)**
- **[Complete Project Demonstration – 8 Minutes](https://youtu.be/SpKwZ8__n_c)**

## Key Features

- **Parcel Booking:** Create shipments with sender, recipient, parcel, and location details.
- **Dynamic Shipping Rates:** Calculate charges based on origin, destination, parcel weight, and service level.
- **Online Payments:** Razorpay payment integration.
- **QR Code Shipping Labels:** Generate labels with secure shipment tokens.
- **Shipment Tracking:** Track parcel movement through different delivery stages.
- **Delivery Agent Scanner:** Scan parcels during pickup, hub operations, and delivery.
- **Return Management:** Create return bookings for delivered shipments.
- **Operations Dashboard:** Monitor bookings, payments, revenue, and service statistics.
- **Hub Management:** Manage hubs, delivery agents, and shipping operations.
- **Email Notifications:** Send shipment updates following scan events.

## Technology Stack

| Component | Technology |
|---|---|
| Backend | Python |
| Framework | Frappe Framework v16 |
| Frontend | Vue 3 |
| UI Components | Frappe UI |
| Styling | Tailwind CSS |
| Database | MariaDB |
| Payment Gateway | Razorpay |
| QR Scanning | HTML5 QR Code |
| Version Control | Git and GitHub |

## Shipment Workflow

The application follows a controlled shipment lifecycle.

1. Customer creates a shipment booking.
2. Shipping charges are calculated according to the configured route and service level.
3. Customer completes the payment.
4. A QR-code shipping label is generated.
5. Delivery agent scans the parcel during pickup.
6. Parcel moves through origin and destination hub operations.
7. Delivery agent completes the delivery scan.
8. Customer can track the shipment until it is delivered.

The shipment status is controlled by a state machine. Each valid scan creates a Scan Event, maintaining a record of shipment movement.

## Data Model

The following Entity Relationship Diagram illustrates the core relationships between users, bookings, hubs, delivery agents, shipping rates, and scan events.

```mermaid
erDiagram
    USER ||--o| DELIVERY_AGENT : "is"
    HUB ||--o{ DELIVERY_AGENT : "works at"
    HUB ||--o{ BOOKING : "origin_hub"
    HUB ||--o{ BOOKING : "destination_hub"
    USER ||--o{ BOOKING : "owner"
    BOOKING ||--o{ SCAN_EVENT : "has"
    HUB |o--o{ SCAN_EVENT : "hub"
    USER ||--o{ SCAN_EVENT : "scanned_by"
    BOOKING |o--o| BOOKING : "return_against"

    HUB {
        string hub_name PK
        string city UK
        string address
        bool active
    }

    DELIVERY_AGENT {
        string name PK
        string user FK
        string hub FK
        string phone
        bool active
    }

    SHIPPING_RATE {
        string name PK
        string origin_city
        string destination_city
        string service_level
        float base_price
        float price_per_kg
    }

    BOOKING {
        string name PK
        string owner FK
        string sender_name
        string origin_city
        string recipient_name
        string destination_city
        float weight_kg
        string service_level
        float amount
        string origin_hub FK
        string destination_hub FK
        bool is_return
        string return_against FK
        string status
        string payment_status
        string razorpay_order_id
        string booking_key UK
        string token
    }

    SCAN_EVENT {
        string name PK
        string booking FK
        int seq
        string scan_type
        string status
        string hub FK
        string scanned_by FK
        string scan_key UK
        string proof
        string note
    }
```

## Installation and Setup

### Prerequisites

- Frappe Bench
- Frappe Framework v16
- Python
- Node.js and npm
- MariaDB
- Razorpay Frappe integration

### 1. Get the applications

```bash
bench get-app https://github.com/bwhtech/razorpay_frappe --branch main
bench --site yoursite install-app razorpay_frappe

bench get-app https://github.com/sahil123-57/courier --branch main
bench --site yoursite install-app courier
```

### 2. Configure the courier secret

Add a secure secret to `sites/yoursite/site_config.json`:

```json
{
  "courier_secret": "your-long-random-secret"
}
```

Keep this secret unchanged after generating shipment tokens.

### 3. Configure Razorpay

Open **Razorpay Settings** in Frappe Desk and configure the required Razorpay credentials.

Configure the payment webhook endpoint:

```text
https://yoursite/razorpay-api/webhook-handler
```

### 4. Install frontend dependencies

```bash
cd apps/courier/frontend
npm install
npm run dev
```

Open the customer application at `/courier` on your configured Frappe site.

## Admin Configuration

Before processing shipments, configure the following:

1. Create hubs for supported cities.
2. Configure shipping rates for the required origin-destination routes and service levels.
3. Create delivery agent users and assign the Delivery Agent role.
4. Create Delivery Agent records and link them to their respective hubs.
5. Create customer users with the Courier Customer role.

## Application Access

| Application | Access |
|---|---|
| Customer Application | `/courier` |
| Delivery Agent Scanner | `/scan` |
| Courier Operations Dashboard | Frappe Desk – Courier Operations |

The scanner requires a logged-in Delivery Agent account.

## Testing

Run the application tests using:

```bash
bench --site yoursite run-tests --app courier
```

The project includes 45 tests:

- 16 unit tests
- 29 integration tests

To run the state machine unit tests separately:

```bash
python -m unittest courier.tests.test_state_machine
```

## Repository

**GitHub:** [sahil123-57/courier](https://github.com/sahil123-57/courier)

**Default Branch:** `main`

## Frontend (Frappe UI)

The portal in `frontend/` is built only with [Frappe UI](https://ui.frappe.io), with light and dark mode.

```bash
cd frontend && npm install
npm run dev                                     # dev server
cd ~/frappe-bench && bench build --app courier  # production build
```

Pages under `/courier`: Dashboard, New booking, Analytics, Tracking, Label, Scanner (agents), Operations (managers).

## Setup and admin

- `bench migrate` creates roles, service levels, shipping zones, default rate cards, every country and state, and demo Indian hubs. Run it again any time: it only adds what is missing.
- **Add a country or state:** create a Country or State in Desk. It appears in the booking form straight away.
- **Pricing:** the price is `max(minimum, base + per kg x weight + per km x distance)`. The Shipping Rate Card is chosen by the lane type (Local, Regional, National, International), worked out from the country and state of both ends. To price a specific city pair, add a Shipping Rate. To price by zone, set a Shipping Zone on the City records.
- **Hubs:** any place can be booked. A place with no hub of its own uses the hub in its state, else the nearest hub by distance. Add more hubs in Desk to improve coverage.
- **Signup:** anyone can sign up at `/login` and gets the Courier Customer role. Give agents the Delivery Agent role and add a Delivery Agent record with their hub.
- **Payments:** Razorpay checkout, the webhook and the Sync payment button all call `courier.payment.process_payment`.
- **Emails:** each scan emails the booking owner and the optional sender and recipient emails.

## Tests

```bash
bench --site <site> run-tests --app courier
```
