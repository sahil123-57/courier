# CourierFlow

A courier app for Frappe. Customers book and pay for parcels, print a QR label and track delivery. Delivery agents scan the label at every stop. Admins manage hubs and prices in Desk.

The customer and agent screens are built only with [Frappe UI](https://ui.frappe.io), with light and dark mode.

## Features

- Book a parcel to any country, state and city, with the price shown before you pay
- Pay with Razorpay
- Print a shipping label with a QR code after payment
- Track each parcel on a live timeline
- Return a delivered parcel
- Scan with the camera at pickup, hubs and delivery. Wrong or repeated scans are rejected
- Add a photo and a signature as proof of delivery
- See the day's delivery route, nearest stop first
- Hold, fail or resume parcels from the Operations page
- Dashboard and analytics charts

## Screenshots

| Dashboard | Booking |
|---|---|
| ![Dashboard](docs/screenshots/01-dashboard-light.png) | ![Booking](docs/screenshots/03-booking-flow.png) |
| **Label and scanner** | **Analytics** |
| ![Scanner](docs/screenshots/14-scanner-print-label.png) | ![Analytics](docs/screenshots/15-analytics-1.png) |

## Installation

Needs a Frappe bench with the `razorpay_frappe` app, and Node.js.

```bash
cd ~/frappe-bench
bench get-app https://github.com/sahil123-57/courier
bench --site <your-site> install-app courier
cd apps/courier/frontend && npm install
cd ~/frappe-bench
bench --site <your-site> migrate
./env/bin/bench build --app courier
bench restart
```

`migrate` adds the roles, default rates, countries, states, demo hubs and the QR signing secret. It is safe to run again.

## Configuration

In Desk, open **Razorpay Settings** and enter your Razorpay test API Key and API Secret.

The QR signing secret is created automatically and stored encrypted in **Courier Settings**. Nothing goes in `site_config.json`.

To send an email on every scan, add an outgoing Email Account in Frappe.

## Roles

| Role | Access |
|---|---|
| Courier Customer | Book, pay, track and return. Given automatically on signup |
| Delivery Agent | Scanner and route pages. Needs a Delivery Agent record with a hub |
| Courier Manager | Operations page and Desk |

## Tests

```bash
bench --site <your-site> set-config allow_tests true
bench --site <your-site> run-tests --app courier
```

## How it works

```mermaid
flowchart LR
    A[Book] --> B[Pay]
    B --> C[Label with QR]
    C --> D[Pickup]
    D --> E[Origin hub]
    E --> F[In transit]
    F --> G[Destination hub]
    G --> H[Out for delivery]
    H --> I[Delivered]
    I -.-> J[Return runs the same steps in reverse]
```

- A scan only works if it is the next correct step at the right hub
- Scanning the same step twice changes nothing
- A parcel cannot be picked up until payment is confirmed
- A returned parcel is a new booking with the hubs swapped

Production build:

- The camera needs `localhost` or HTTPS
- The Razorpay webhook needs a public address. On a local machine, use the Sync payment button

## License

MIT
