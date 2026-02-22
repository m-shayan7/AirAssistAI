function TicketCard({ ticket }) {
  if (!ticket) return null

  return (
    <div className="ticket-card">
      <div className="ticket-head">
        <p className="ticket-brand">AIR ASSIST</p>
        <p className="ticket-type">Mobile Boarding Pass</p>
      </div>

      <div className="ticket-block">
        <p className="ticket-name">{ticket.passenger_name}</p>
        <p className="ticket-meta">Email: {ticket.email}</p>
        <p className="ticket-meta">PNR: {ticket.pnr}</p>
        <p className="ticket-meta">Contact: {ticket.contact_number}</p>
      </div>

      <div className="ticket-route">
        <div className="ticket-city">{ticket.source}</div>
        <div className="ticket-arrow">→</div>
        <div className="ticket-city">{ticket.destination}</div>
      </div>

      <div className="ticket-airports">
        <p>Source: {ticket.source_airport}</p>
        <p>Destination: {ticket.destination_airport}</p>
      </div>

      <div className="ticket-bottom">
        <p>Date: {ticket.date}</p>
        <p>Time: {ticket.time}</p>
        <p>Airline: {ticket.airline_name}</p>
        <p>Gate: {ticket.gate}</p>
        <p>Entrance: {ticket.entrance}</p>
      </div>
    </div>
  )
}

export default TicketCard
