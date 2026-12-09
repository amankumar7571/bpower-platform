/* API client + tiny auth/cart store. API base comes from VITE_API_URL at deploy
time; locally the Vite dev server proxies /api to localhost:8000. */
const BASE = import.meta.env.VITE_API_URL || "";

export function getToken() {
  return localStorage.getItem("bpower_token") || "";
}
export function getUser() {
  try {
    return JSON.parse(localStorage.getItem("bpower_user") || "null");
  } catch {
    return null;
  }
}
export function saveAuth(data) {
  localStorage.setItem("bpower_token", data.access_token);
  localStorage.setItem("bpower_user", JSON.stringify(data.user));
}
export function clearAuth() {
  localStorage.removeItem("bpower_token");
  localStorage.removeItem("bpower_user");
}

export async function api(path, { method = "GET", body, auth = false } = {}) {
  const headers = { "Content-Type": "application/json" };
  if (auth) headers.Authorization = `Bearer ${getToken()}`;
  const res = await fetch(BASE + path, {
    method,
    headers,
    body: body ? JSON.stringify(body) : undefined,
  });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(data.detail || `Request failed (${res.status})`);
  return data;
}

/* Cart lives in localStorage: [{product_id, name, price, vendor, qty}] */
export function getCart() {
  try {
    return JSON.parse(localStorage.getItem("bpower_cart") || "[]");
  } catch {
    return [];
  }
}
export function setCart(items) {
  localStorage.setItem("bpower_cart", JSON.stringify(items));
  window.dispatchEvent(new Event("bpower-cart"));
}
export function addToCart(product, qty = 1) {
  const cart = getCart();
  const line = cart.find((l) => l.product_id === product.id);
  if (line) line.qty = Math.min(10, line.qty + qty);
  else
    cart.push({
      product_id: product.id,
      name: product.name,
      price: Number(product.price),
      vendor: product.vendor,
      qty,
    });
  setCart(cart);
}
export function cartCount() {
  return getCart().reduce((n, l) => n + l.qty, 0);
}
export function cartTotal() {
  return getCart().reduce((n, l) => n + l.price * l.qty, 0);
}
