export type Theme = 'gray' | 'blue' | 'green' | 'amber' | 'red' | 'violet'

export type Booking = {
  name: string
  recipient_name: string
  destination_city: string
  status: string
  payment_status: 'Unpaid' | 'Paid' | 'Not Needed'
  is_return: 0 | 1
  creation: string
}

/** Status values written by courier/state_machine.py and courier/scan.py */
export const FORWARD_FLOW = [
  'Booked & Paid',
  'Picked Up',
  'In at Origin Hub',
  'In Transit',
  'In at Destination Hub',
  'Out for Delivery',
  'Delivered',
]

export const RETURN_FLOW = [
  'Return Requested',
  'Return Picked Up',
  'Return In at Pickup Hub',
  'Return In Transit',
  'Return In at Drop Hub',
  'Return Out for Delivery',
  'Returned',
]

const DONE = ['Delivered', 'Returned']
const NOT_MOVING = ['Unpaid', 'Booked & Paid', 'Delivered', 'Returned', 'Delivery Failed', 'On Hold']

export const isDelivered = (s: string) => DONE.includes(s)
export const isInTransit = (s: string) => !NOT_MOVING.includes(s)
export const isReturnStatus = (s: string) => s.startsWith('Return')

export function statusTheme(status: string): Theme {
  if (DONE.includes(status)) return 'green'
  if (status === 'Delivery Failed') return 'red'
  if (status === 'Unpaid' || status === 'On Hold') return 'amber'
  if (status === 'Booked & Paid') return 'gray'
  if (isReturnStatus(status)) return 'violet'
  return 'blue'
}

export function errorMessage(e: any): string {
  return (
    e?.messages?.[0] ||
    e?.exc_type ||
    e?.message ||
    'Something went wrong. Please try again.'
  )
}

export const inr = (n: number | string) =>
  new Intl.NumberFormat('en-IN', {
    style: 'currency',
    currency: 'INR',
    maximumFractionDigits: 0,
  }).format(Number(n || 0))

export function formatDate(value: string) {
  if (!value) return ''
  const d = new Date(value.replace(' ', 'T'))
  return d.toLocaleDateString('en-IN', { day: 'numeric', month: 'short', year: 'numeric' })
}

export function formatDateTime(value: string) {
  if (!value) return ''
  const d = new Date(value.replace(' ', 'T'))
  return d.toLocaleString('en-IN', {
    day: 'numeric',
    month: 'short',
    hour: 'numeric',
    minute: '2-digit',
  })
}
