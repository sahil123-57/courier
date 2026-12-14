
import { reactive } from 'vue'
import { call } from 'frappe-ui'

declare global {
  interface Window {
    csrf_token?: string
  }
}

export const account = reactive({
  loaded: false,
  user: '',
  fullName: 'User',
  image: '',
  isAgent: false,
  isManager: false,
})

export async function loadAccount() {
  try {
    const me: any = await call('courier.api.get_account')

    account.user = me.user
    account.fullName = me.full_name
    account.image = me.image
    account.isAgent = !!me.is_agent
    account.isManager = !!me.is_manager
  } catch (e: any) {
    // Redirect unauthenticated users to login
    if (
      e?.httpStatus === 401 ||
      e?.httpStatus === 403 ||
      /login/i.test(String(e?.message))
    ) {
      const back = encodeURIComponent(
        window.location.pathname + window.location.search
      )
      window.location.href = `/login?redirect-to=${back}`
    } else {
      console.error('Unable to load account:', e)
    }
  } finally {
    account.loaded = true
  }
}

export async function logout() {
  try {
    const response = await fetch('/api/method/logout', {
      method: 'POST',
      credentials: 'same-origin',
      headers: {
        'X-Frappe-CSRF-Token': window.csrf_token || '',
      },
    })

    if (!response.ok) {
      throw new Error(`Logout failed: ${response.status}`)
    }
  } catch (error) {
    console.error('Logout error:', error)
  } finally {
    window.location.href = '/login'
  }
}
