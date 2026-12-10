import { useEffect, useState } from "react";
import {
  addToCart, api, cartCount, cartTotal, clearAuth, getCart, getUser,
  saveAuth, setCart,
} from "./api";

/* ---------- tiny hash router ---------- */
function useRoute() {
  const [route, setRoute] = useState(window.location.hash.slice(1) || "/compare");
  useEffect(() => {
    const on = () => setRoute(window.location.hash.slice(1) || "/compare");
    window.addEventListener("hashchange", on);
    return () => window.removeEventListener("hashchange", on);
  }, []);
  return route;
}
const go = (r) => (window.location.hash = r);
const fmt = (n) => `₹${Number(n).toFixed(0)}`;
const timeAgo = (iso) => {
  if (!iso) return "—";
  const m = Math.max(0, Math.round((Date.now() - new Date(iso)) / 60000));
  return m < 1 ? "just now" : m < 60 ? `${m} min ago` : `${Math.floor(m / 60)}h ${m % 60}m ago`;
};

/* ---------- Product photos: local files under /images/ (9 Dec 2026).
   Real pack shots sourced via image search; emoji tile is the fallback
   when a product has no photo file or the file fails to load. ---------- */
const PHOTOS = {
  "Amul Milk 500ml": "amul-milk",
  "Tata Salt 1kg": "tata-salt",
  "Aashirvaad Atta 5kg": "aashirvaad-atta",
  "Fortune Oil 1L": "fortune-oil",
  "Maggi 70g": "maggi",
  "Amul Butter 100g": "amul-butter",
  "Tata Tea Gold 250g": "tata-tea-gold",
  "Parle-G Biscuits 200g": "parle-g",
  "Colgate Toothpaste 150g": "colgate",
  "Ariel Detergent 1kg": "ariel",
  "Banana Robusta 1kg": "banana",
  "Brown Bread 400g": "brown-bread",
  "Onion 1kg": "onion",
  "Coca-Cola 750ml": "coca-cola",
  "Farm Fresh Eggs (12 pc)": "eggs",
  "Organic Honey 500g": "honey",
  "Basmati Rice 5kg": "basmati-rice",
  "Handmade Soap Pack (3 pc)": "soap",
  "Almonds 500g": "almonds",
  "Cold-Pressed Coconut Oil 1L": "coconut-oil",
};
function ProductPhoto({ name, emoji }) {
  const [failed, setFailed] = useState(false);
  const slug = PHOTOS[name];
  if (!slug || failed) return <div className="emoji">{emoji || "🛒"}</div>;
  return (
    <img className="photo-img" src={`/images/${slug}.jpg`} alt={name}
      loading="lazy" onError={() => setFailed(true)} />
  );
}

/* ---------- Compare (Task 1) ---------- */
function Compare() {
  const [q, setQ] = useState("");
  const [sort, setSort] = useState("relevance");
  const [platform, setPlatform] = useState("");
  const [inStock, setInStock] = useState(false);
  const [data, setData] = useState(null);
  const [platforms, setPlatforms] = useState([]);
  const [err, setErr] = useState("");

  useEffect(() => { api("/api/compare/platforms").then(setPlatforms).catch(() => {}); }, []);
  useEffect(() => {
    const t = setTimeout(() => {
      api(`/api/compare/search?q=${encodeURIComponent(q)}&sort=${sort}&platform=${platform}&in_stock_only=${inStock}`)
        .then(setData).catch((e) => setErr(e.message));
    }, 250);
    return () => clearTimeout(t);
  }, [q, sort, platform, inStock]);

  return (
    <div className="page">
      <div className="hero">
        <h1>Compare grocery prices<span className="badge">{data && data.data_source === "live + mock" ? "live + mock — 67 live rows read 9 Dec 2026" : "mock data — live extraction design in README"}</span></h1>
        <p>Search any product and see what it costs on Blinkit, Zepto, Swiggy Instamart, BigBasket and JioMart — lowest price highlighted.</p>
      </div>
      <div className="toolbar">
        <div className="field search"><label>Search product</label>
          <input value={q} onChange={(e) => setQ(e.target.value)} placeholder="Try: milk, salt, atta, Maggi…" /></div>
        <div className="field"><label>Sort by</label>
          <select value={sort} onChange={(e) => setSort(e.target.value)}>
            <option value="relevance">Relevance</option>
            <option value="price_asc">Price: low to high</option>
            <option value="price_desc">Price: high to low</option>
            <option value="discount">Biggest discount</option>
          </select></div>
        <div className="field"><label>Platform</label>
          <select value={platform} onChange={(e) => setPlatform(e.target.value)}>
            <option value="">All platforms</option>
            {platforms.map((p) => <option key={p.id} value={p.name}>{p.name}</option>)}
          </select></div>
        <label style={{ display: "flex", gap: 6, alignItems: "center", paddingBottom: 10 }}>
          <input type="checkbox" checked={inStock} onChange={(e) => setInStock(e.target.checked)} style={{ width: "auto" }} />
          In stock only</label>
      </div>
      {err && <div className="err">{err}</div>}
      {!data ? <div className="empty">Loading prices…</div> : data.count === 0 ? (
        <div className="empty">No products match “{q}”. Try milk, salt, atta, oil or Maggi.</div>
      ) : (
        <>
          <p className="muted">{data.count} product{data.count > 1 ? "s" : ""} · prices refresh every 30 min when live extraction is on</p>
          {data.data_source === "live + mock" && (
            <p className="muted">Live rows read 9 Dec 2026 on Aman's laptop, two runs (~10:15 and 10:30–11:01 IST) — Blinkit in Muradnagar 201206, JioMart in 201206, Zepto and BigBasket in Ghaziabad 201009 (neither serves 201206), Swiggy Instamart 2 of 14 before its login wall. JioMart does not sell banana, bread or onion at 201206. All other rows are mock data.</p>
          )}
          <div className="grid">
            {data.results.map((p) => (
              <div className="card" key={p.id}>
                <div className="photo"><ProductPhoto name={p.name} emoji={p.image_url} /></div>
                <div className="card-top">
                  <div><h3>{p.name}</h3><div className="sub">{p.brand} · {p.unit} · {p.category}</div></div>
                  <div className="best"><div className="lbl">Best price</div><div className="amt">{fmt(p.lowest_price)}</div></div>
                </div>
                <table className="price-table">
                  <thead><tr><th>Platform</th><th>Price</th><th>Off</th><th>Delivery</th></tr></thead>
                  <tbody>
                    {p.prices.map((r) => (
                      <tr key={r.platform} className={p.lowest_platform === r.platform && r.in_stock ? "lowest" : ""}>
                        <td><span className="plat">{r.platform}
                          {p.lowest_platform === r.platform && r.in_stock && <span className="lowest-tag">LOWEST</span>}
                          {r.source === "live" ? <span className="live-tag">LIVE</span> : <span className="mock-tag">mock</span>}
                        </span>
                          {r.variant_note && <div className="variant-note">{r.variant_note}</div>}
                        </td>
                        <td>{r.in_stock ? <span className="price-val">{fmt(r.price)}{r.mrp > r.price && <span className="strike">{fmt(r.mrp)}</span>}</span> : <span className="out">Out of stock</span>}</td>
                        <td>{r.discount_pct > 0 ? `${Number(r.discount_pct).toFixed(0)}%` : "—"}</td>
                        <td>{r.delivery_eta_min ? `~${r.delivery_eta_min} min` : "—"}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
                <div className="updated">Best: {fmt(p.lowest_price)} on {p.lowest_platform} · updated {timeAgo(p.last_updated)}</div>
              </div>
            ))}
          </div>
        </>
      )}
    </div>
  );
}

/* ---------- Shop (Task 2: customer) ---------- */
function Shop() {
  const [q, setQ] = useState("");
  const [cat, setCat] = useState("");
  const [sort, setSort] = useState("relevance");
  const [cats, setCats] = useState([]);
  const [data, setData] = useState(null);
  const [msg, setMsg] = useState("");
  useEffect(() => { api("/api/shop/categories").then(setCats).catch(() => {}); }, []);
  useEffect(() => {
    const t = setTimeout(() => {
      api(`/api/shop/products?search=${encodeURIComponent(q)}&category=${cat}&sort=${sort}`)
        .then(setData).catch(() => {});
    }, 250);
    return () => clearTimeout(t);
  }, [q, cat, sort]);
  return (
    <div className="page">
      <div className="hero"><h1>Marketplace</h1><p>Shop from independent vendors — FreshKart, DailyNeeds and more. One cart, one checkout, orders split per vendor automatically.</p></div>
      <div className="toolbar">
        <div className="field search"><label>Search products</label>
          <input value={q} onChange={(e) => setQ(e.target.value)} placeholder="Search honey, rice, almonds…" /></div>
        <div className="field"><label>Category</label>
          <select value={cat} onChange={(e) => setCat(e.target.value)}>
            <option value="">All categories</option>
            {cats.map((c) => <option key={c.id} value={c.name}>{c.name}</option>)}
          </select></div>
        <div className="field"><label>Sort by</label>
          <select value={sort} onChange={(e) => setSort(e.target.value)}>
            <option value="relevance">Relevance</option>
            <option value="price_asc">Price: low to high</option>
            <option value="price_desc">Price: high to low</option>
            <option value="name">Name A–Z</option>
          </select></div>
      </div>
      {msg && <div className="ok">{msg}</div>}
      {!data ? <div className="empty">Loading…</div> : data.count === 0 ? <div className="empty">No products found.</div> : (
        <div className="grid">
          {data.results.map((p) => (
            <div className="card" key={p.id}>
              <div className="photo"><ProductPhoto name={p.name} emoji={p.image_url} /></div>
              <div className="card-top">
                <div><h3>{p.name}</h3><div className="sub">{p.brand} · {p.unit} · sold by <b>{p.vendor}</b></div></div>
                <div className="best"><div className="lbl">Price</div><div className="amt">{fmt(p.price)}{p.mrp > p.price && <span className="strike">{fmt(p.mrp)}</span>}</div></div>
              </div>
              <p className="muted" style={{ fontSize: 13 }}>{p.description}</p>
              <div>
                {p.stock_qty <= 5 && p.stock_qty > 0 && <span className="badge">Only {p.stock_qty} left</span>}
                {p.stock_qty === 0 && <span className="badge red">Out of stock</span>}
              </div>
              <div style={{ marginTop: 12 }}>
                <button className="btn" disabled={p.stock_qty === 0} onClick={() => { addToCart(p); setMsg(`${p.name} added to cart.`); }}>
                  Add to cart</button>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}

/* ---------- Cart + checkout ---------- */
function Cart() {
  const [cart, setCartState] = useState(getCart());
  const [address, setAddress] = useState("KIET, Ghaziabad, UP 201206");
  const [method, setMethod] = useState("upi");
  const [err, setErr] = useState("");
  const [done, setDone] = useState(null);
  const user = getUser();
  useEffect(() => {
    const on = () => setCartState(getCart());
    window.addEventListener("bpower-cart", on);
    return () => window.removeEventListener("bpower-cart", on);
  }, []);
  const checkout = async () => {
    if (!user) { go("/login"); return; }
    setErr("");
    try {
      const order = await api("/api/orders/checkout", {
        method: "POST", auth: true,
        body: { items: cart.map((l) => ({ product_id: l.product_id, qty: l.qty })), address, payment_method: method },
      });
      setCart([]); setDone(order);
    } catch (e) { setErr(e.message); }
  };
  if (done) return (
    <div className="page"><div className="ok">Order #{done.id} placed! Total {fmt(done.total_amount)} · {done.vendor_orders.length} vendor sub-order(s) · payment {done.payment.status} ({done.payment.txn_ref})</div>
      <p>Each vendor now sees only their part of your order. Track it under <a href="#/orders">My Orders</a>.</p>
      <button className="btn" onClick={() => go("/shop")}>Continue shopping</button></div>
  );
  return (
    <div className="page">
      <div className="hero"><h1>Your cart</h1></div>
      {err && <div className="err">{err}</div>}
      {cart.length === 0 ? <div className="empty">Your cart is empty. <a href="#/shop">Browse the marketplace →</a></div> : (
        <>
          <table className="data"><thead><tr><th>Product</th><th>Vendor</th><th>Qty</th><th>Price</th><th>Total</th><th></th></tr></thead>
            <tbody>{cart.map((l) => (
              <tr key={l.product_id}><td>{l.name}</td><td>{l.vendor}</td><td>{l.qty}</td>
                <td>{fmt(l.price)}</td><td>{fmt(l.price * l.qty)}</td>
                <td><button className="btn ghost small" onClick={() => setCart(cart.filter((x) => x.product_id !== l.product_id))}>Remove</button></td></tr>
            ))}</tbody></table>
          <p style={{ fontSize: 18 }}>Total: <b>{fmt(cartTotal())}</b></p>
          <div className="form">
            <div className="row"><label>Delivery address</label>
              <textarea value={address} onChange={(e) => setAddress(e.target.value)} rows={2} /></div>
            <div className="row"><label>Payment (mock — no real money moves)</label>
              <select value={method} onChange={(e) => setMethod(e.target.value)}>
                <option value="upi">UPI</option><option value="card">Card</option><option value="cod">Cash on delivery</option>
              </select></div>
            {!user && <p className="muted">You need to <a href="#/login">sign in</a> to check out.</p>}
            <button className="btn orange" onClick={checkout}>Place order · {fmt(cartTotal())}</button>
          </div>
        </>
      )}
    </div>
  );
}

/* ---------- Orders (customer history) ---------- */
function Orders() {
  const [orders, setOrders] = useState(null);
  const [err, setErr] = useState("");
  useEffect(() => { api("/api/orders/mine", { auth: true }).then(setOrders).catch((e) => setErr(e.message)); }, []);
  return (
    <div className="page"><div className="hero"><h1>My orders</h1></div>
      {err && <div className="err">{err} — <a href="#/login">sign in</a></div>}
      {!orders ? <div className="empty">Loading…</div> : orders.length === 0 ? <div className="empty">No orders yet.</div> : orders.map((o) => (
        <div className="card" key={o.id} style={{ marginBottom: 14 }}>
          <h3>Order #{o.id} <span className="badge green">{o.status}</span></h3>
          <div className="sub">{new Date(o.created_at).toLocaleString()} · {fmt(o.total_amount)} · {o.payment_method.toUpperCase()} · {o.payment?.status}</div>
          {o.vendor_orders.map((vo) => (
            <div key={vo.id} style={{ fontSize: 14, marginBottom: 4 }}>
              {vo.vendor}: {fmt(vo.subtotal)} — <b>{vo.status}</b></div>
          ))}
          {o.items.map((i, idx) => <div key={idx} className="muted" style={{ fontSize: 13 }}>{i.product_name} × {i.qty} — {fmt(i.line_total)}</div>)}
        </div>
      ))}
    </div>
  );
}

/* ---------- Vendor dashboard ---------- */
function Vendor() {
  const user = getUser();
  const [tab, setTab] = useState("products");
  const [profile, setProfile] = useState(null);
  const [products, setProducts] = useState([]);
  const [orders, setOrders] = useState([]);
  const [sett, setSett] = useState(null);
  const [cats, setCats] = useState([]);
  const [err, setErr] = useState("");
  const [msg, setMsg] = useState("");
  const [form, setForm] = useState({ name: "", brand: "", unit: "", description: "", price: "", mrp: "", stock_qty: 10, category_id: "" });
  const [store, setStore] = useState({ store_name: "", description: "" });

  const load = () => {
    api("/api/vendors/mine", { auth: true }).then(setProfile).catch((e) => setErr(e.message));
    api("/api/vendors/products", { auth: true }).then(setProducts).catch(() => {});
    api("/api/vendors/orders", { auth: true }).then(setOrders).catch(() => {});
    api("/api/vendors/settlements", { auth: true }).then(setSett).catch(() => {});
    api("/api/shop/categories").then(setCats).catch(() => {});
  };
  useEffect(load, []);
  if (!user) return <div className="page"><div className="err">Sign in as a vendor first. <a href="#/login">Sign in</a></div></div>;

  const register = async () => {
    try { const r = await api("/api/vendors/register", { method: "POST", auth: true, body: store }); setMsg(`Registered “${r.store_name}” — status: ${r.status}. An admin must approve you before you can list products.`); load(); }
    catch (e) { setErr(e.message); }
  };
  const saveProduct = async () => {
    try {
      await api("/api/vendors/products", { method: "POST", auth: true,
        body: { ...form, price: Number(form.price), mrp: Number(form.mrp) || null, stock_qty: Number(form.stock_qty), category_id: Number(form.category_id) || null } });
      setMsg("Product added."); setForm({ name: "", brand: "", unit: "", description: "", price: "", mrp: "", stock_qty: 10, category_id: "" }); load();
    } catch (e) { setErr(e.message); }
  };
  const setStatus = async (id, status) => {
    try { await api(`/api/vendors/orders/${id}/status`, { method: "PUT", auth: true, body: { status } }); setMsg(`Sub-order ${id} → ${status}`); load(); }
    catch (e) { setErr(e.message); }
  };

  return (
    <div className="page">
      <div className="hero"><h1>Vendor dashboard</h1>
        <p>{profile ? `${profile.store_name} · status: ${profile.status} · commission ${Number(profile.commission_rate) * 100}%` : "Register your store to start selling."}</p></div>
      {err && <div className="err">{err}</div>}
      {msg && <div className="ok">{msg}</div>}
      {!profile && (
        <div className="card form"><h3>Register as a vendor</h3>
          <div className="row"><label>Store name</label><input value={store.store_name} onChange={(e) => setStore({ ...store, store_name: e.target.value })} /></div>
          <div className="row"><label>Description</label><textarea value={store.description} onChange={(e) => setStore({ ...store, description: e.target.value })} rows={2} /></div>
          <button className="btn" onClick={register}>Register store</button></div>
      )}
      {profile && (
        <>
          <div className="tabs">
            {["products", "orders", "settlements"].map((t) => (
              <button key={t} className={tab === t ? "active" : ""} onClick={() => setTab(t)}>{t[0].toUpperCase() + t.slice(1)}</button>
            ))}
          </div>
          {tab === "products" && (
            <>
              <div className="card form" style={{ marginBottom: 16 }}>
                <h3>Add a product</h3>
                <div className="row"><label>Name</label><input value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} /></div>
                <div className="row"><label>Brand / Unit</label>
                  <div style={{ display: "flex", gap: 8 }}>
                    <input value={form.brand} placeholder="Brand" onChange={(e) => setForm({ ...form, brand: e.target.value })} />
                    <input value={form.unit} placeholder="e.g. 500g" onChange={(e) => setForm({ ...form, unit: e.target.value })} />
                  </div></div>
                <div className="row"><label>Category</label>
                  <select value={form.category_id} onChange={(e) => setForm({ ...form, category_id: e.target.value })}>
                    <option value="">—</option>{cats.map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}
                  </select></div>
                <div className="row"><label>Price / MRP / Stock</label>
                  <div style={{ display: "flex", gap: 8 }}>
                    <input type="number" value={form.price} placeholder="Price ₹" onChange={(e) => setForm({ ...form, price: e.target.value })} />
                    <input type="number" value={form.mrp} placeholder="MRP ₹" onChange={(e) => setForm({ ...form, mrp: e.target.value })} />
                    <input type="number" value={form.stock_qty} placeholder="Stock" onChange={(e) => setForm({ ...form, stock_qty: e.target.value })} />
                  </div></div>
                <button className="btn" onClick={saveProduct}>Add product</button>
                {profile.status !== "approved" && <p className="muted">Your registration is {profile.status} — products can be added after admin approval.</p>}
              </div>
              {products.length === 0 ? <div className="empty">No products yet.</div> : (
                <table className="data"><thead><tr><th>Product</th><th>Price</th><th>Stock</th><th></th></tr></thead>
                  <tbody>{products.map((p) => (
                    <tr key={p.id}><td>{p.name}</td><td>{fmt(p.price)}</td><td>{p.stock_qty}</td>
                      <td><button className="btn ghost small" onClick={async () => { try { await api(`/api/vendors/products/${p.id}`, { method: "DELETE", auth: true }); setMsg("Product removed/deactivated."); load(); } catch (e) { setErr(e.message); } }}>Delete</button></td></tr>
                  ))}</tbody></table>
              )}
            </>
          )}
          {tab === "orders" && (orders.length === 0 ? <div className="empty">No orders yet.</div> : orders.map((o) => (
            <div className="card" key={o.vendor_order_id} style={{ marginBottom: 12 }}>
              <h3>Sub-order #{o.vendor_order_id} (Order #{o.order_id}) <span className="badge green">{o.status}</span></h3>
              <div className="sub">Customer: {o.customer} · {fmt(o.subtotal)} · commission {fmt(o.commission?.amount)} ({o.commission?.status})</div>
              {o.items.map((i, idx) => <div key={idx} className="muted" style={{ fontSize: 13 }}>{i.product_name} × {i.qty} — {fmt(i.line_total)}</div>)}
              <div style={{ display: "flex", gap: 8, marginTop: 10 }}>
                {["confirmed", "shipped", "delivered"].map((s) => (
                  <button key={s} className="btn small" disabled={o.status === s} onClick={() => setStatus(o.vendor_order_id, s)}>Mark {s}</button>
                ))}
              </div>
            </div>
          )))}
          {tab === "settlements" && sett && (
            <div className="stat-grid">
              <div className="stat"><b>{fmt(sett.pending_commission)}</b><span>Commission pending</span></div>
              <div className="stat"><b>{fmt(sett.settled_commission)}</b><span>Commission settled</span></div>
              <div className="stat"><b>{fmt(sett.payable)}</b><span>Payable to you</span></div>
              <div className="stat"><b>{Number(sett.commission_rate) * 100}%</b><span>Your commission rate</span></div>
            </div>
          )}
        </>
      )}
    </div>
  );
}

/* ---------- Admin panel ---------- */
function Admin() {
  const [tab, setTab] = useState("vendors");
  const [stats, setStats] = useState(null);
  const [vendors, setVendors] = useState([]);
  const [orders, setOrders] = useState([]);
  const [comms, setComms] = useState([]);
  const [err, setErr] = useState("");
  const [msg, setMsg] = useState("");
  const [catName, setCatName] = useState("");
  const load = () => {
    api("/api/admin/stats", { auth: true }).then(setStats).catch((e) => setErr(e.message));
    api("/api/admin/vendors", { auth: true }).then(setVendors).catch(() => {});
    api("/api/admin/orders", { auth: true }).then(setOrders).catch(() => {});
    api("/api/admin/commissions", { auth: true }).then(setComms).catch(() => {});
  };
  useEffect(load, []);
  const act = async (fn, okMsg) => { try { await fn(); setMsg(okMsg); load(); } catch (e) { setErr(e.message); } };
  return (
    <div className="page">
      <div className="hero"><h1>Admin panel</h1><p>Approve vendors, manage categories, watch every order and settle commissions.</p></div>
      {err && <div className="err">{err}</div>}
      {msg && <div className="ok">{msg}</div>}
      {stats && (
        <div className="stat-grid">
          <div className="stat"><b>{stats.users}</b><span>Users</span></div>
          <div className="stat"><b>{stats.vendors}</b><span>Vendors ({stats.vendors_pending} pending)</span></div>
          <div className="stat"><b>{stats.products}</b><span>Marketplace products</span></div>
          <div className="stat"><b>{stats.orders}</b><span>Orders</span></div>
          <div className="stat"><b>{fmt(stats.revenue)}</b><span>Total revenue</span></div>
          <div className="stat"><b>{fmt(stats.commission_pending)}</b><span>Commission pending</span></div>
        </div>
      )}
      <div className="tabs">
        {["vendors", "orders", "commissions", "categories"].map((t) => (
          <button key={t} className={tab === t ? "active" : ""} onClick={() => setTab(t)}>{t[0].toUpperCase() + t.slice(1)}</button>
        ))}
      </div>
      {tab === "vendors" && (
        <table className="data"><thead><tr><th>Store</th><th>Owner</th><th>Status</th><th>Orders</th><th></th></tr></thead>
          <tbody>{vendors.map((v) => (
            <tr key={v.id}><td>{v.store_name}</td><td>{v.owner_name}<br /><span className="muted">{v.owner_email}</span></td>
              <td><span className={`badge ${v.status === "approved" ? "green" : v.status === "pending" ? "" : "red"}`}>{v.status}</span></td>
              <td>{v.orders}</td>
              <td style={{ display: "flex", gap: 6 }}>
                {v.status !== "approved" && <button className="btn small" onClick={() => act(() => api(`/api/admin/vendors/${v.id}/approve`, { method: "PUT", auth: true }), `${v.store_name} approved.`)}>Approve</button>}
                {v.status !== "rejected" && <button className="btn ghost small" onClick={() => act(() => api(`/api/admin/vendors/${v.id}/reject`, { method: "PUT", auth: true }), `${v.store_name} rejected.`)}>Reject</button>}
              </td></tr>
          ))}</tbody></table>
      )}
      {tab === "orders" && (orders.length === 0 ? <div className="empty">No orders yet.</div> : orders.map((o) => (
        <div className="card" key={o.id} style={{ marginBottom: 12 }}>
          <h3>Order #{o.id} <span className="badge green">{o.status}</span> — {fmt(o.total_amount)}</h3>
          <div className="sub">{new Date(o.created_at).toLocaleString()} · {o.payment_method} · {o.payment?.status}</div>
          {o.vendor_orders.map((vo) => <div key={vo.id} style={{ fontSize: 14 }}>{vo.vendor}: {fmt(vo.subtotal)} — {vo.status}</div>)}
        </div>
      )))}
      {tab === "commissions" && (
        <table className="data"><thead><tr><th>Vendor</th><th>Order</th><th>Subtotal</th><th>Rate</th><th>Commission</th><th>Status</th><th></th></tr></thead>
          <tbody>{comms.map((c) => (
            <tr key={c.id}><td>{c.vendor}</td><td>#{c.order_id}</td><td>{fmt(c.subtotal)}</td>
              <td>{Number(c.rate) * 100}%</td><td>{fmt(c.amount)}</td><td>{c.status}</td>
              <td>{c.status === "pending" && <button className="btn small" onClick={() => act(() => api(`/api/admin/commissions/${c.id}/settle`, { method: "PUT", auth: true }), "Commission settled.")}>Settle</button>}</td></tr>
          ))}</tbody></table>
      )}
      {tab === "categories" && (
        <div className="card form">
          <h3>Add a category</h3>
          <div className="row"><label>Category name</label><input value={catName} onChange={(e) => setCatName(e.target.value)} placeholder="e.g. Spices" /></div>
          <button className="btn" onClick={() => act(() => api("/api/admin/categories", { method: "POST", auth: true, body: { name: catName } }), `Category “${catName}” added.`)}>Add category</button>
        </div>
      )}
    </div>
  );
}

/* ---------- Auth ---------- */
function AuthForm({ mode }) {
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [role, setRole] = useState("customer");
  const [err, setErr] = useState("");
  const submit = async () => {
    try {
      const data = mode === "login"
        ? await api("/api/auth/login", { method: "POST", body: { email, password } })
        : await api("/api/auth/register", { method: "POST", body: { name, email, password, role } });
      saveAuth(data);
      go(data.user.role === "admin" ? "/admin" : data.user.role === "vendor" ? "/vendor" : "/shop");
      window.location.reload();
    } catch (e) { setErr(e.message); }
  };
  const demo = (em, pw) => { setEmail(em); setPassword(pw); };
  return (
    <div className="page"><div className="form card">
      <h2>{mode === "login" ? "Sign in" : "Create account"}</h2>
      {err && <div className="err">{err}</div>}
      {mode === "register" && <div className="row"><label>Name</label><input value={name} onChange={(e) => setName(e.target.value)} /></div>}
      <div className="row"><label>Email</label><input value={email} onChange={(e) => setEmail(e.target.value)} /></div>
      <div className="row"><label>Password</label><input type="password" value={password} onChange={(e) => setPassword(e.target.value)} /></div>
      {mode === "register" && <div className="row"><label>I am a…</label>
        <select value={role} onChange={(e) => setRole(e.target.value)}>
          <option value="customer">Customer — I want to shop</option>
          <option value="vendor">Vendor — I want to sell</option>
        </select></div>}
      <button className="btn" onClick={submit}>{mode === "login" ? "Sign in" : "Create account"}</button>
      <p className="muted" style={{ marginTop: 14 }}>
        {mode === "login" ? <>No account? <a href="#/register">Create one</a></> : <>Already have an account? <a href="#/login">Sign in</a></>}
      </p>
      <hr style={{ border: "none", borderTop: "1px solid var(--line)", margin: "16px 0" }} />
      <p className="muted" style={{ fontSize: 13 }}>Demo accounts (passwords in README):</p>
      <div style={{ display: "flex", gap: 8, flexWrap: "wrap" }}>
        <button className="btn ghost small" onClick={() => demo("customer@bpower.demo", "Customer@1234")}>Customer demo</button>
        <button className="btn ghost small" onClick={() => demo("vendor1@bpower.demo", "Vendor@1234")}>Vendor demo</button>
        <button className="btn ghost small" onClick={() => demo("admin@bpower.demo", "Admin@1234")}>Admin demo</button>
      </div>
    </div></div>
  );
}

/* ---------- App shell ---------- */
export default function App() {
  const route = useRoute();
  const user = getUser();
  const [count, setCount] = useState(cartCount());
  useEffect(() => {
    const on = () => setCount(cartCount());
    window.addEventListener("bpower-cart", on);
    return () => window.removeEventListener("bpower-cart", on);
  }, []);
  const link = (r, label) => (
    <a href={`#${r}`} className={route === r ? "active" : ""}>{label}</a>
  );
  return (
    <>
      <header className="topbar">
        <a className="logo" href="#/compare">B-Power<span>.</span></a>
        <nav>
          {link("/compare", "🔍 Compare Prices")}
          {link("/shop", "🛍️ Marketplace")}
          {user && link("/orders", "My Orders")}
          {user?.role === "vendor" && link("/vendor", "Vendor Dashboard")}
          {user?.role === "admin" && link("/admin", "Admin")}
        </nav>
        <div className="spacer" />
        <a href="#/cart" className="cart-link">🛒 Cart ({count})</a>
        {user ? (
          <><span className="userchip">{user.name} · {user.role}</span>
            <button className="btn ghost small" onClick={() => { clearAuth(); go("/compare"); window.location.reload(); }}>Sign out</button></>
        ) : (
          <><a href="#/login" className="signin-link">Sign in</a>
            <a href="#/register"><button className="btn small">Join free</button></a></>
        )}
      </header>
      {route === "/compare" && <Compare />}
      {route === "/shop" && <Shop />}
      {route === "/cart" && <Cart />}
      {route === "/orders" && <Orders />}
      {route === "/vendor" && <Vendor />}
      {route === "/admin" && <Admin />}
      {route === "/login" && <AuthForm mode="login" />}
      {route === "/register" && <AuthForm mode="register" />}
      {!["/compare", "/shop", "/cart", "/orders", "/vendor", "/admin", "/login", "/register"].includes(route) && <Compare />}
      <footer className="footer">
        B-Power · Quick-commerce price comparison + multi-vendor marketplace ·
        67 of 78 price rows are live, read 9 Dec 2026 on all 5 platforms; the rest are seed/mock data. Live extraction design in the README &amp; architecture doc.
      </footer>
    </>
  );
}
