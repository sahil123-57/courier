import { call, toast } from 'frappe-ui'
import { errorMessage } from './utils'

export type Checkout = { booking: string; amount: number; order_id: string | null; key_id: string | null }

function loadRazorpay() {
  return new Promise<void>((resolve, reject) => {
    if (window.Razorpay) return resolve()
    const s = document.createElement('script')
    s.src = 'https://checkout.razorpay.com/v1/checkout.js'
    s.onload = () => resolve()
    s.onerror = () => reject(new Error('Could not load Razorpay. Check your internet connection.'))
    document.body.appendChild(s)
  })
}

/**
 * Opens Razorpay checkout. Returns false when Razorpay is not set up on this
 * site (development mode), so the caller can offer the test payment instead.
 */
export async function openCheckout(c: Checkout, onPaid: () => void, onPending: () => void) {
  if (!c.key_id || !c.order_id) return false
  await loadRazorpay()
  const rz = new window.Razorpay({
    key: c.key_id,
    order_id: c.order_id,
    amount: Math.round(c.amount * 100),
    currency: 'INR',
    name: 'CourierFlow',
    description: `Shipment ${c.booking}`,
    theme: { color: '#171717' },
    modal: { ondismiss: () => onPending() },
    handler: async (r: any) => {
      try {
        const res: any = await call('courier.api.confirm_payment', {
          booking: c.booking,
          order_id: r.razorpay_order_id,
          payment_id: r.razorpay_payment_id,
          signature: r.razorpay_signature,
        })
        if (res?.success) onPaid()
        else {
          toast.info('Payment received. Confirmation is pending, use Sync payment in a moment.')
          onPending()
        }
      } catch (e) {
        toast.error(errorMessage(e))
        onPending()
      }
    },
  })
  rz.on?.('payment.failed', (r: any) =>
    toast.error(r?.error?.description || 'The payment failed. You can try again.'),
  )
  rz.open()
  return true
}

export async function syncPayment(booking: string): Promise<boolean> {
  try {
    const res: any = await call('courier.api.sync_payment', { booking })
    if (res?.success) {
      toast.success('Payment confirmed')
      return true
    }
    toast.info(res?.message || 'Payment confirmation is pending')
  } catch (e) {
    toast.error(errorMessage(e))
  }
  return false
}
