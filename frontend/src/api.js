const API_BASE = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000'

async function request(path, options = {}) {
  const response = await fetch(`${API_BASE}${path}`, {
    headers: {
      'Content-Type': 'application/json',
      ...(options.headers || {}),
    },
    ...options,
  })

  if (!response.ok) {
    let message = 'Request failed.'
    try {
      const payload = await response.json()
      message = payload.detail || payload.message || message
    } catch (error) {
      message = `${message} (${response.status})`
    }
    throw new Error(message)
  }

  return response.json()
}

export function signup(data) {
  return request('/signup', {
    method: 'POST',
    body: JSON.stringify(data),
  })
}

export function login(data) {
  return request('/login', {
    method: 'POST',
    body: JSON.stringify(data),
  })
}

export function sendChat(data) {
  return request('/chat', {
    method: 'POST',
    body: JSON.stringify(data),
  })
}

export function getHistory(customerId) {
  return request(`/history/${customerId}`)
}

export function getBookings(customerId) {
  return request(`/bookings/${customerId}`)
}
