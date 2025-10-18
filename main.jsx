import React from 'react'
import { createRoot } from 'react-dom/client'
import './styles.css'

// Header component: mostra il titolo del sito e una breve descrizione.
function Header() {
  return (
    <header className="site-header">
      <div className="container">
        <h1 className="logo">Vinted Bot</h1>
        <p className="tagline">Trova i migliori articoli di marca al prezzo più basso</p>
      </div>
    </header>
  )
}

// SearchBar component: input e bottone di ricerca. Modificare markup e classi per cambiare stile/posizionamento.
function SearchBar({ query, setQuery, onSearch }) {
  return (
    <div className="search-bar">
      <input
        className="search-input"
        value={query}
        onChange={e => setQuery(e.target.value)}
        placeholder="Cerca (es. Nike, giacca, taglia S)..."
      />
      <button className="search-button" onClick={() => onSearch(query)}>Cerca</button>
    </div>
  )
}

// Filters component: mostra i brand e alcuni filtri base. I commenti indicano dove aggiungere nuovi filtri.
function Filters({ brands, selectedBrand, setSelectedBrand, priceMin, setPriceMin, priceMax, setPriceMax }) {
  return (
    <aside className="filters">
      <div className="filter-block">
        <label className="filter-label">Brand</label>
        <select value={selectedBrand} onChange={e=>setSelectedBrand(e.target.value)}>
          <option value="">Tutti</option>
          {brands.map(b => <option key={b} value={b}>{b}</option>)}
        </select>
      </div>

      <div className="filter-block">
        <label className="filter-label">Prezzo min</label>
        <input type="number" value={priceMin ?? ''} onChange={e=>setPriceMin(e.target.value ? Number(e.target.value) : undefined)} />
      </div>

      <div className="filter-block">
        <label className="filter-label">Prezzo max</label>
        <input type="number" value={priceMax ?? ''} onChange={e=>setPriceMax(e.target.value ? Number(e.target.value) : undefined)} />
      </div>

      {/* Qui puoi aggiungere altri filtri: taglia, condizione, spedizione, località */}
    </aside>
  )
}

// ListingCard component: rappresenta una singola inserzione. Commenti indicano come personalizzare il layout.
function ListingCard({ item }) {
  return (
    <div className="card">
      <a className="card-link" href={item.url} target="_blank" rel="noreferrer">
        <div className="card-image-wrap">
          {item.image_url ? (
            <img className="card-image" src={item.image_url} alt={item.title} />
          ) : (
            <div className="card-image placeholder">No image</div>
          )}
        </div>
        <div className="card-body">
          <h3 className="card-title">{item.title}</h3>
          <div className="card-meta">
            <span className="price">{item.price ?? '-'} {item.currency ?? '€'}</span>
            <span className="brand">{item.brand}</span>
          </div>
        </div>
      </a>
    </div>
  )
}

// ListingsGrid component: container per la griglia di card. Modificare CSS per cambiare colonne/responsività.
function ListingsGrid({ items }) {
  if (!items || items.length === 0) return <div className="no-results">Nessun risultato</div>
  return (
    <div className="listings-grid">
      {items.map(it => <ListingCard key={it.id} item={it} />)}
    </div>
  )
}

// App component: orchestrazione generale, fetch di brands e listings, gestione stato e filtri.
function App() {
  const [brands, setBrands] = React.useState([])
  const [listings, setListings] = React.useState([])
  const [query, setQuery] = React.useState('')
  const [selectedBrand, setSelectedBrand] = React.useState('')
  const [priceMin, setPriceMin] = React.useState(undefined)
  const [priceMax, setPriceMax] = React.useState(undefined)

  // Carica i brand all'avvio dell'app
  React.useEffect(() => {
    fetch('/api/brands').then(r=>r.json()).then(setBrands).catch(()=>setBrands([]))
  }, [])

  // Funzione per eseguire ricerca con filtri. Puoi aggiungere altri parametri alla query.
  async function search(q) {
    const params = new URLSearchParams()
    if (q) params.set('q', q)
    if (selectedBrand) params.set('brand', selectedBrand)
    if (priceMin != null) params.set('price_min', String(priceMin))
    if (priceMax != null) params.set('price_max', String(priceMax))

    const res = await fetch(`/api/listings?${params.toString()}`)
    const data = await res.json()
    setListings(data)
  }

  // Avvia una ricerca al caricamento per mostrare i risultati iniziali
  React.useEffect(() => { search('') }, [])

  return (
    <div>
      <Header />
      <main className="container main-grid">
        <div className="main-col">
          <SearchBar query={query} setQuery={setQuery} onSearch={search} />
          <ListingsGrid items={listings} />
        </div>
        <div className="side-col">
          <Filters
            brands={brands}
            selectedBrand={selectedBrand}
            setSelectedBrand={setSelectedBrand}
            priceMin={priceMin}
            setPriceMin={setPriceMin}
            priceMax={priceMax}
            setPriceMax={setPriceMax}
          />
        </div>
      </main>
      <footer className="site-footer">
        <div className="container">Questo è uno skeleton — personalizza grafica e comportamento come preferisci.</div>
      </footer>
    </div>
  )
}

createRoot(document.getElementById('root')).render(<App />)
