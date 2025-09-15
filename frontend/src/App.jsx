import React, { useState } from "react"
import "./styles.css"

const API = "http://localhost:8000"

export default function App() {
  const [recs, setRecs] = useState([])
  const [acciones, setAcciones] = useState([])
  const [cryptos, setCryptos] = useState([])
  const [loading, setLoading] = useState(false)

  const [monto, setMonto] = useState(1)
  const [plazo, setPlazo] = useState("corto")
  const [riesgo, setRiesgo] = useState("medio")
  const [sector, setSector] = useState("general")

  async function pedirRecs() {
    setLoading(true)
    try {
      const res = await fetch(`${API}/api/recomendaciones`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ monto, plazo, riesgo, sector })
      })
      const data = await res.json()
      setRecs(data.items || [])
    } finally {
      setLoading(false)
    }
  }

  async function pedirAcciones() {
    setLoading(true)
    try {
      const res = await fetch(`${API}/api/recomendaciones`)
      const data = await res.json()
      setAcciones(data.items || [])
    } finally {
      setLoading(false)
    }
  }

  async function pedirCryptos() {
    setLoading(true)
    try {
      const res = await fetch(`${API}/api/bomba`)
      const data = await res.json()
      setCryptos(data.items || [])
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="app">
      {/* 🔹 Hero Section */}
      <section className="hero">
        <div className="hero-text">
          <h1>RFC</h1>
          <h2>Running From Camp</h2>
          <p>
            Asesor financiero impulsado por <span>IA</span>. Tres opciones interactivas
            que analizan noticias en tiempo real, detectan oportunidades y guardan tu historial.
            Diseñado en gris con detalles <span>LED pink</span>.
          </p>
          <div className="hero-buttons">
            <button className="btn-primary">Empezar ahora</button>
            <button className="btn-secondary">Ver demo</button>
          </div>
        </div>
        <div className="hero-panel">
          <h3>Panel — Vista previa</h3>
          <p>Señales: 12</p>
          <p>Watchlist: 8</p>
          <p>Riesgo extremo: 3</p>
          <p>Última recomendación: $TSLA · alto potencial en 24–48h</p>
        </div>
      </section>

      {/* 🔹 Config Form */}
      <section className="config">
        <h2>Configurar búsqueda</h2>
        <div className="form-grid">
          <label>
            💵 Monto
            <input
              type="number"
              value={monto}
              min={-1}
              onChange={(e) => setMonto(Number(e.target.value))}
              className="input"
            />
          </label>
          <label>
            ⏳ Plazo
            <select value={plazo} onChange={(e) => setPlazo(e.target.value)} className="input">
              <option value="corto">Corto</option>
              <option value="medio">Medio</option>
              <option value="largo">Largo</option>
            </select>
          </label>
          <label>
            ⚡ Riesgo
            <select value={riesgo} onChange={(e) => setRiesgo(e.target.value)} className="input">
              <option value="bajo">Bajo</option>
              <option value="medio">Medio</option>
              <option value="alto">Alto</option>
              <option value="extremo">Extremo</option>
            </select>
          </label>
          <label>
            🏭 Sector
            <select value={sector} onChange={(e) => setSector(e.target.value)} className="input">
              <option value="general">General</option>
              <option value="tecnologia">Tecnología</option>
              <option value="energia">Energía</option>
              <option value="salud">Salud</option>
              <option value="finanzas">Finanzas</option>
              <option value="consumo">Consumo</option>
            </select>
          </label>
        </div>
      </section>

      {/* 🔹 Categorías */}
      <section className="categories">
        <CategoryCard
          title="📊 Analizar"
          desc="Explora el mercado con IA. Filtra por riesgo, sector y plazo."
          onClick={pedirRecs}
          loading={loading}
        />
        <CategoryCard
          title="📈 Oportunidades en Acciones"
          desc="Movimientos recientes en el mercado bursátil con alto potencial."
          onClick={pedirAcciones}
          loading={loading}
        />
        <CategoryCard
          title="💎 Oportunidades en Criptos"
          desc="Tendencias emergentes en monedas digitales y tokens volátiles."
          onClick={pedirCryptos}
          loading={loading}
        />
      </section>

      {/* 🔹 Resultados */}
      <Results title="Recomendaciones" items={recs} color="#ff2dac" />
      <Results title="Oportunidades en Acciones" items={acciones} color="#ff2d6b" />
      <Results title="Oportunidades en Criptos" items={cryptos} color="#00e5ff" />
    </div>
  )
}

/* 🔹 Componentes auxiliares */
function CategoryCard({ title, desc, onClick, loading }) {
  return (
    <div className="category-card">
      <h3>{title}</h3>
      <p>{desc}</p>
      <button onClick={onClick} disabled={loading}>
        {loading ? "Cargando..." : "Explorar"}
      </button>
    </div>
  )
}

function Results({ title, items, color }) {
  return (
    <section>
      <h2 style={{ marginLeft: "10%" }}>{title}</h2>
      {items.length === 0 ? <p style={{ marginLeft: "10%" }}>No hay resultados todavía.</p> : (
        <div className="results-grid">
          {items.map((it, i) => (
            <div key={i} className="result-card" style={{ borderColor: color }}>
              <h3>{it.ticker || it.activo || "Sin ticker"}</h3>
              <p>{it.motivo}</p>
              {it.precio && <p>💵 Precio: {it.precio}</p>}
              {it.estimacion && <p>📈 Estimación: {it.estimacion}</p>}
              {it.url && <a href={it.url} target="_blank" rel="noreferrer">🌐 Ver fuente</a>}
              {it.tags?.length > 0 && <p style={{ fontSize: "0.8rem" }}>Tags: {it.tags.join(", ")}</p>}
            </div>
          ))}
        </div>
      )}
    </section>
  )
}
