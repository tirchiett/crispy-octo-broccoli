// app.js - logica frontend standalone per frontend_static
// - fetchBrands: carica la lista dei brand dall'API (/api/brands)
// - fetchListings: carica le inserzioni in base ai parametri
// - renderListings: crea le card e le inserisce nel DOM

const apiBase = '/api'

async function fetchBrands(){
  try{
    const res = await fetch(`${apiBase}/brands`)
    return await res.json()
  }catch(e){ console.error('brands fetch error', e); return [] }
}

async function fetchListings(params={}){
  try{
    const qs = new URLSearchParams(params)
    const res = await fetch(`${apiBase}/listings?${qs.toString()}`)
    return await res.json()
  }catch(e){ console.error('listings fetch error', e); return [] }
}

function renderListings(items){
  const container = document.getElementById('results')
  container.innerHTML = ''
  if(!items || items.length === 0){ container.innerHTML = '<div class="no-results">Nessun risultato</div>'; return }
  items.forEach(it => {
    const el = document.createElement('div')
    el.className = 'card'
    el.innerHTML = `
      <a class="card-link" href="${it.url}" target="_blank">
        <div class="card-image-wrap">
          ${it.image_url ? `<img class="card-image" src="${it.image_url}" alt="${it.title}"/>` : `<div class="card-image placeholder">No image</div>`}
        </div>
        <div class="card-body">
          <h3 class="card-title">${it.title || ''}</h3>
          <div class="card-meta">
            <span class="price">${it.price || '-'} ${it.currency || '€'}</span>
            <span class="brand">${it.brand || ''}</span>
          </div>
        </div>
      </a>
    `
    container.appendChild(el)
  })
}

// Inizializzazione: collega eventi e carica i brand
async function init(){
  const brands = await fetchBrands()
  const brandSelect = document.getElementById('brandSelect')
  brands.forEach(b => {
    const opt = document.createElement('option')
    opt.value = b
    opt.textContent = b
    brandSelect.appendChild(opt)
  })

  document.getElementById('searchBtn').addEventListener('click', async ()=>{
    const q = document.getElementById('searchInput').value
    const params = { q }
    const priceMin = document.getElementById('priceMin').value
    const priceMax = document.getElementById('priceMax').value
    const brand = document.getElementById('brandSelect').value
    if(priceMin) params.price_min = priceMin
    if(priceMax) params.price_max = priceMax
    if(brand) params.brand = brand
    const items = await fetchListings(params)
    renderListings(items)
  })

  document.getElementById('applyFilters').addEventListener('click', async ()=>{
    const q = document.getElementById('searchInput').value
    const params = { q }
    const priceMin = document.getElementById('priceMin').value
    const priceMax = document.getElementById('priceMax').value
    const brand = document.getElementById('brandSelect').value
    if(priceMin) params.price_min = priceMin
    if(priceMax) params.price_max = priceMax
    if(brand) params.brand = brand
    const items = await fetchListings(params)
    renderListings(items)
  })

  // Carica inizialmente alcune inserzioni
  const initial = await fetchListings({})
  renderListings(initial)
}

init()
