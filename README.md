# CourierFlow

CourierFlow is a courier and parcel tracking app built on [Frappe](https://frappeframework.com). Customers book a parcel, pay online, print a shipping label and track the delivery. Delivery agents scan the label at every stop. The admin manages hubs, agents and prices.

The customer and agent screens are built only with [Frappe UI](https://ui.frappe.io) (Vue 3). They work in light mode and dark mode.

Repository: https://github.com/sahil123-57/courier

## Features

**Customer**
- Book a parcel with sender, receiver, address, weight and service type
- Choose any country, state and city
- See the price before paying
- Pay with Razorpay, with a Sync payment button if the checkout closes early
- Print a shipping label with a signed QR code, only after payment
- Track the parcel live on a timeline
- Return a delivered parcel
- See a dashboard and analytics charts

**Delivery agent**
- Scan the label with the phone or laptop camera
- Scan at pickup, hub in, hub out and delivery
- Add a photo and a signature as proof of delivery
- See today's route, nearest stop first, with an Open in Maps link

**Admin**
- Manage hubs, agents, countries, states, service levels and prices in Desk
- See every parcel that is on the way
- Hold a parcel, mark a failed delivery, or resume it

## How it works

1. The customer books a parcel and pays.
2. After payment, the parcel gets a secret signed code. The QR code on the label holds this code.
3. The agent scans the label. The app allows only the next correct step:
   Booked & Paid, Picked Up, In at Origin Hub, In Transit, In at Destination Hub, Out for Delivery, Delivered.
4. A wrong step, a wrong hub or a fake code is rejected.
5. Scanning the same step twice changes nothing.
6. Every scan is saved in a log. The parcel status comes from this log and cannot be edited by hand.
7. A return is a new booking that goes the same way in the opposite direction.

**Payment rules**
- A parcel cannot be picked up until payment is confirmed.
- The label prints only after payment.
- A retry cannot charge twice or create two shipments.
- The checkout, the Sync payment button and the webhook all use the same function, `courier.payment.process_payment`.

**Price rules**
- The price depends on the country, the state, the distance and the weight.
- A parcel within one city, one state, one country, or to another country is priced differently.
- A rate for one exact pair of cities, or zones set on cities, override the default rates.

**Hub rules**
- Any source and destination can be booked.
- A place with no hub uses the hub in its state, or else the nearest hub.

## Tech stack

| Part | Tools |
|---|---|
| Backend | Frappe, Python, MariaDB |
| Frontend | Vue 3, Frappe UI 1.3, Vue Router, Tailwind |
| Maps and codes | Leaflet, qrcode, html5-qrcode |
| Payments | Razorpay |

## Installation

Requirements: a Frappe bench, Node.js and the `razorpay_frappe` app.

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

Running `migrate` adds the roles, service levels, shipping zones, default rate cards, all countries and states, and demo hubs in six Indian cities if there are none. It is safe to run again.

## Configuration

Create a secret key that signs the QR codes. Keep it private.

```bash
bench --site <your-site> set-config courier_secret "$(openssl rand -hex 24)"
```

In Desk, open **Razorpay Settings** and enter your Razorpay test API Key and API Secret.

Optional settings:
- **Email on scan:** add an outgoing Email Account in Frappe. Scans work without it.
- **Webhook:** point a Razorpay webhook at `/razorpay-api/webhook-handler` on a public address. Without it, use the Sync payment button.

## Roles

| Role | What the person can do |
|---|---|
| Courier Customer | Book, pay, track, print labels and return. Given automatically on signup |
| Delivery Agent | Use the scanner and route pages at their hub. Needs a Delivery Agent record |
| Courier Manager | See all parcels and manage the data |

## Screens

All screens open under `/courier`:
Dashboard, New booking, Analytics, Tracking, Label, Scanner, My route and Operations.

## Development

```bash
cd frontend
npm install
npm run dev
```

Production build:

```bash
cd ~/frappe-bench
./env/bin/bench build --app courier
```

## Testing

```bash
bench --site <your-site> set-config allow_tests true
bench --site <your-site> run-tests --app courier
```

The tests cover:
- correct and wrong scan steps
- double scans
- payment before pickup
- the return flow
- signed tokens
- prices, lane types and the nearest hub
- route ordering
- who can see which booking
- holds and failed deliveries
- the payment hook

The pure Python tests also run without a site:

```bash
python3 -m unittest courier.tests.test_pricing courier.tests.test_state_machine
```

## Project structure

```
courier/
  courier/
    api.py              functions the screens call
    state_machine.py    allowed scan steps
    scan.py             scan handling, returns, admin actions
    signing.py          signed QR tokens
    payment.py          Razorpay orders and confirmation
    pricing.py          price and hub choice
    calc.py             distance and route maths
    notify.py           optional emails
    setup.py            default data
    courier/doctype/    Booking, Scan Event, Hub, Shipping Rate Card and more
    tests/              unit and database tests
  frontend/
    src/pages/          Dashboard, NewBooking, Tracking, Label, Scanner, Route, Operations, Analytics
    src/components/     AppShell, LocationFields, SignaturePad, RouteMap and more
    src/lib/            helpers for payment, account, upload and locations
```

## Known limits

- The camera works only on `localhost` or an HTTPS address. On a phone, use an HTTPS tunnel or paste the token.
- Route order uses city positions, so stops in one city are grouped.
- Razorpay webhooks need a public address. On a local computer, use the Sync payment button.

## License

See the [LICENSE](LICENSE) file.
