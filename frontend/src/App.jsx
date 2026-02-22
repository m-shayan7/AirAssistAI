import { useEffect, useMemo, useRef, useState } from 'react'
import { getBookings, getHistory, login, sendChat, signup } from './api'
import TicketCard from './components/TicketCard'

const CUSTOMER_KEY = 'air_assist_customer'

const loginDefaults = { email: '', password: '' }
const signupDefaults = {
  name: '',
  email: '',
  phone: '',
  address: '',
  password: '',
  confirm_password: '',
}

function formatTimestamp(value) {
  if (!value) return ''
  const date = new Date(value)
  if (Number.isNaN(date.getTime())) return value
  return date.toLocaleString([], {
    hour: '2-digit',
    minute: '2-digit',
    month: 'short',
    day: 'numeric',
  })
}

function normalizeConversations(payloadConversations) {
  return (payloadConversations || []).map((conversation) => ({
    conversation_id: conversation.conversation_id,
    title: conversation.title,
    preview: conversation.preview,
    message_count: conversation.message_count || 0,
    started_at: conversation.started_at,
    updated_at: conversation.updated_at,
    messages: (conversation.messages || []).map((message, index) => ({
      id: `${conversation.conversation_id}-${index}-${message.timestamp || index}`,
      role: message.role,
      text: message.message,
      timestamp: message.timestamp,
      ticket: null,
    })),
  }))
}

function fallbackConversationFromHistory(history) {
  if (!history || history.length === 0) return []
  return [
    {
      conversation_id: 'legacy-001',
      title: 'Previous Conversation',
      preview: history[history.length - 1]?.message || 'Conversation history',
      message_count: history.length,
      started_at: history[0]?.timestamp,
      updated_at: history[history.length - 1]?.timestamp,
      messages: history.map((item, index) => ({
        id: `legacy-${index}`,
        role: item.role,
        text: item.message,
        timestamp: item.timestamp,
        ticket: null,
      })),
    },
  ]
}

function App() {
  const [customer, setCustomer] = useState(() => {
    const saved = localStorage.getItem(CUSTOMER_KEY)
    return saved ? JSON.parse(saved) : null
  })

  const [authMode, setAuthMode] = useState('login')
  const [loginForm, setLoginForm] = useState(loginDefaults)
  const [signupForm, setSignupForm] = useState(signupDefaults)

  const [authLoading, setAuthLoading] = useState(false)
  const [chatLoading, setChatLoading] = useState(false)

  const [authError, setAuthError] = useState('')
  const [chatError, setChatError] = useState('')

  const [chatInput, setChatInput] = useState('')
  const [bookings, setBookings] = useState([])

  const [conversations, setConversations] = useState([])
  const [activeConversationId, setActiveConversationId] = useState(null)

  const bottomRef = useRef(null)

  const activeConversation = useMemo(
    () => conversations.find((item) => item.conversation_id === activeConversationId) || null,
    [conversations, activeConversationId]
  )

  const messages = activeConversation?.messages || []

  const loadHistory = async (customerId, preferredConversationId = null) => {
    const historyPayload = await getHistory(customerId)
    const normalized =
      historyPayload.conversations && historyPayload.conversations.length > 0
        ? normalizeConversations(historyPayload.conversations)
        : fallbackConversationFromHistory(historyPayload.history)

    setConversations(normalized)

    const desired = preferredConversationId || activeConversationId || historyPayload.active_conversation_id || null
    const chosen = normalized.find((item) => item.conversation_id === desired)
    const nextConversationId = chosen?.conversation_id || normalized[0]?.conversation_id || null

    setActiveConversationId(nextConversationId)
  }

  useEffect(() => {
    if (!customer) return

    ;(async () => {
      try {
        await loadHistory(customer.customer_id)
      } catch (error) {
        setConversations([])
        setActiveConversationId(null)
      }

      try {
        const bookingPayload = await getBookings(customer.customer_id)
        setBookings(bookingPayload.bookings || [])
      } catch (error) {
        setBookings([])
      }
    })()
  }, [customer])

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages])

  const handleLogin = async (event) => {
    event.preventDefault()
    setAuthError('')
    setAuthLoading(true)

    try {
      const payload = await login(loginForm)
      setCustomer(payload.customer)
      localStorage.setItem(CUSTOMER_KEY, JSON.stringify(payload.customer))
      setLoginForm(loginDefaults)
    } catch (error) {
      setAuthError(error.message)
    } finally {
      setAuthLoading(false)
    }
  }

  const handleSignup = async (event) => {
    event.preventDefault()
    setAuthError('')
    setAuthLoading(true)

    try {
      const payload = await signup(signupForm)
      setCustomer(payload.customer)
      localStorage.setItem(CUSTOMER_KEY, JSON.stringify(payload.customer))
      setSignupForm(signupDefaults)
    } catch (error) {
      setAuthError(error.message)
    } finally {
      setAuthLoading(false)
    }
  }

  const handleSendMessage = async (event) => {
    event.preventDefault()
    if (!chatInput.trim() || !customer || chatLoading) return

    const outgoingText = chatInput.trim()
    setChatError('')
    setChatInput('')
    setChatLoading(true)

    try {
      const response = await sendChat({
        customer_id: customer.customer_id,
        message: outgoingText,
        conversation_id: activeConversationId,
      })

      await loadHistory(customer.customer_id, response.conversation_id)

      const bookingPayload = await getBookings(customer.customer_id)
      setBookings(bookingPayload.bookings || [])
    } catch (error) {
      setChatError(error.message)
      setChatInput(outgoingText)
    } finally {
      setChatLoading(false)
    }
  }

  const handleNewChat = () => {
    setActiveConversationId(null)
    setChatError('')
  }

  const handleSelectConversation = (conversationId) => {
    setActiveConversationId(conversationId)
    setChatError('')
  }

  const handleLogout = () => {
    setCustomer(null)
    setConversations([])
    setActiveConversationId(null)
    setBookings([])
    setChatInput('')
    localStorage.removeItem(CUSTOMER_KEY)
  }

  if (!customer) {
    return (
      <div className="page-shell auth-view">
        <div className="aurora aurora-a" />
        <div className="aurora aurora-b" />

        <main className="auth-shell fade-up">
          <section className="brand-panel">
            <p className="brand-chip">AIR ASSIST</p>
            <h1>Airline Support Chatbot</h1>
            <p>
              Login or signup to manage bookings, cancellations, policy questions, and journey or profile updates.
            </p>
            <div className="brand-points">
              <p>Rule-based backend orchestration</p>
              <p>CSV powered lightweight database</p>
              <p>Conversation-based chat history</p>
            </div>
          </section>

          <section className="auth-panel">
            <div className="mode-toggle">
              <button
                type="button"
                className={authMode === 'login' ? 'active' : ''}
                onClick={() => {
                  setAuthMode('login')
                  setAuthError('')
                }}
              >
                Login
              </button>
              <button
                type="button"
                className={authMode === 'signup' ? 'active' : ''}
                onClick={() => {
                  setAuthMode('signup')
                  setAuthError('')
                }}
              >
                Sign Up
              </button>
            </div>

            {authMode === 'login' ? (
              <form className="form-grid" onSubmit={handleLogin}>
                <label>
                  Email
                  <input
                    type="email"
                    value={loginForm.email}
                    onChange={(event) => setLoginForm((prev) => ({ ...prev, email: event.target.value }))}
                    required
                  />
                </label>
                <label>
                  Password
                  <input
                    type="password"
                    value={loginForm.password}
                    onChange={(event) => setLoginForm((prev) => ({ ...prev, password: event.target.value }))}
                    required
                  />
                </label>
                <button type="submit" disabled={authLoading}>
                  {authLoading ? 'Logging in...' : 'Login'}
                </button>
                <p className="helper">Make signup or login to go to the dashboard.</p>
              </form>
            ) : (
              <form className="form-grid" onSubmit={handleSignup}>
                <label>
                  Username
                  <input
                    type="text"
                    value={signupForm.name}
                    onChange={(event) => setSignupForm((prev) => ({ ...prev, name: event.target.value }))}
                    required
                  />
                </label>
                <label>
                  Email
                  <input
                    type="email"
                    value={signupForm.email}
                    onChange={(event) => setSignupForm((prev) => ({ ...prev, email: event.target.value }))}
                    required
                  />
                </label>
                <label>
                  Contact Number
                  <input
                    type="text"
                    value={signupForm.phone}
                    onChange={(event) => setSignupForm((prev) => ({ ...prev, phone: event.target.value }))}
                    required
                  />
                </label>
                <label>
                  Address
                  <input
                    type="text"
                    value={signupForm.address}
                    onChange={(event) => setSignupForm((prev) => ({ ...prev, address: event.target.value }))}
                    required
                  />
                </label>
                <label>
                  Password
                  <input
                    type="password"
                    value={signupForm.password}
                    onChange={(event) => setSignupForm((prev) => ({ ...prev, password: event.target.value }))}
                    required
                  />
                </label>
                <label>
                  Confirm Password
                  <input
                    type="password"
                    value={signupForm.confirm_password}
                    onChange={(event) =>
                      setSignupForm((prev) => ({ ...prev, confirm_password: event.target.value }))
                    }
                    required
                  />
                </label>
                <button type="submit" disabled={authLoading}>
                  {authLoading ? 'Creating account...' : 'Sign Up'}
                </button>
              </form>
            )}

            {authError ? <p className="error-text">{authError}</p> : null}
          </section>
        </main>
      </div>
    )
  }

  return (
    <div className="page-shell">
      <div className="aurora aurora-a" />
      <div className="aurora aurora-b" />

      <main className="home-shell fade-up">
        <aside className="left-panel">
          <div className="profile-card">
            <p className="brand-chip">AIR ASSIST</p>
            <h2>Hello, {customer.name}</h2>
            <p>{customer.email}</p>
            <p>{customer.phone}</p>
            <button type="button" onClick={handleLogout}>
              Logout
            </button>
          </div>

          <div className="history-card">
            <div className="history-toolbar">
              <h3>Chat Conversations</h3>
              <button type="button" onClick={handleNewChat}>
                New Chat
              </button>
            </div>

            {conversations.length === 0 ? (
              <p className="empty-text">No conversations yet.</p>
            ) : (
              <div className="history-list">
                {conversations.map((conversation) => (
                  <button
                    key={conversation.conversation_id}
                    type="button"
                    className={`history-session ${
                      conversation.conversation_id === activeConversationId ? 'active' : ''
                    }`}
                    onClick={() => handleSelectConversation(conversation.conversation_id)}
                  >
                    <div className="history-session-head">
                      <p>{conversation.title}</p>
                      <span>{Math.ceil(conversation.message_count / 2)} turns</span>
                    </div>
                    <small>{conversation.preview}</small>
                    <time>{formatTimestamp(conversation.updated_at)}</time>
                  </button>
                ))}
              </div>
            )}
          </div>

          <div className="history-card bookings-card">
            <h3>My Bookings</h3>
            {bookings.length === 0 ? (
              <p className="empty-text">No bookings found.</p>
            ) : (
              <div className="history-list">
                {bookings.slice(0, 5).map((booking) => (
                  <div key={booking.booking_id} className="history-item">
                    <p>
                      {booking.source} → {booking.destination}
                    </p>
                    <span>
                      {booking.date} | PNR {booking.pnr} | {booking.status}
                    </span>
                  </div>
                ))}
              </div>
            )}
          </div>
        </aside>

        <section className="chat-panel">
          <header className="chat-header">
            <h1>AIR ASSIST Chatbot</h1>
            <p>
              {activeConversation
                ? `${activeConversation.message_count} messages in this conversation`
                : 'Start a new conversation and ask anything about bookings, updates, or policies.'}
            </p>
          </header>

          <div className="chat-messages">
            {messages.length === 0 ? (
              <div className="empty-chat">
                <p>Type a message to start a fresh conversation.</p>
              </div>
            ) : (
              messages.map((message) => (
                <article
                  key={message.id}
                  className={`bubble ${message.role === 'user' ? 'bubble-user' : 'bubble-bot'}`}
                >
                  <p>{message.text}</p>
                  {message.ticket ? <TicketCard ticket={message.ticket} /> : null}
                  <span>{formatTimestamp(message.timestamp)}</span>
                </article>
              ))
            )}
            <div ref={bottomRef} />
          </div>

          <form className="chat-input-row" onSubmit={handleSendMessage}>
            <input
              type="text"
              value={chatInput}
              onChange={(event) => setChatInput(event.target.value)}
              placeholder="Type message..."
              disabled={chatLoading}
            />
            <button type="submit" disabled={chatLoading}>
              {chatLoading ? 'Sending...' : 'Send'}
            </button>
          </form>

          {chatError ? <p className="error-text">{chatError}</p> : null}
        </section>
      </main>
    </div>
  )
}

export default App
