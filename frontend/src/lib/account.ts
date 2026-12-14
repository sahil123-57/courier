import { reactive } from 'vue'
import { call } from 'frappe-ui'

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
    // Not logged in: send the person to the login page and come back here
    if (e?.httpStatus === 401 || e?.httpStatus === 403 || /login/i.test(String(e?.message))) {
      const back = encodeURIComponent(window.location.pathname)
      window.location.href = `/login?redirect-to=${back}`
    }
  } finally {
    account.loaded = true
  }
}

export function logout() {
  window.location.href = '/api/method/logout'
}
