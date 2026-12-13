"use strict";
let accessToken = "";
const result = document.querySelector("#result");
const message = document.querySelector("#message");
const query = document.querySelector("#liquidaciones");
const logout = document.querySelector("#logout");
async function request(path, options = {}) {
  const response = await fetch(path, { ...options, cache: "no-store" });
  const body = await response.json();
  if (!response.ok) throw new Error(body.error || `HTTP ${response.status}`);
  return body;
}
document.querySelector("#login").addEventListener("submit", async (event) => {
  event.preventDefault();
  const password = document.querySelector("#password");
  try {
    const body = await request("/api/v1/auth/login", {method: "POST", headers: {"Content-Type": "application/json"}, body: JSON.stringify({username: document.querySelector("#username").value, password: password.value})});
    accessToken = body.access_token;
    query.disabled = logout.disabled = false;
    message.textContent = "Sesión iniciada. El token vence en 15 minutos.";
  } catch (error) { message.textContent = error.message; }
  finally { password.value = ""; }
});
document.querySelector("#health").addEventListener("click", async () => {
  try { result.textContent = JSON.stringify(await request("/health"), null, 2); }
  catch (error) { result.textContent = error.message; }
});
query.addEventListener("click", async () => {
  try { result.textContent = JSON.stringify(await request("/api/v1/liquidaciones", {headers: {Authorization: `Bearer ${accessToken}`}}), null, 2); }
  catch (error) { result.textContent = error.message; }
});
logout.addEventListener("click", () => {
  accessToken = "";
  query.disabled = logout.disabled = true;
  result.textContent = "Sesión cerrada en este navegador.";
  message.textContent = "";
});
