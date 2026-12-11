// All calls to the FastAPI backend live here, so the components stay simple.
// NEXT_PUBLIC_ variables are built into the browser code at build time.
const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

async function request(path, options = {}) {
  let response;
  try {
    response = await fetch(`${API_URL}${path}`, {
      headers: { "Content-Type": "application/json" },
      ...options,
    });
  } catch {
    throw new Error(`Cannot reach the API at ${API_URL}. Is it running?`);
  }

  const body = await response.json().catch(() => null);
  if (!response.ok) {
    // The API always sends errors as {"detail": "..."}
    throw new Error(body?.detail || `Request failed (${response.status})`);
  }
  return body;
}

export function createTransfer({ customerId, recipientId, amount }) {
  return request("/transfers", {
    method: "POST",
    // amount stays a string ("100.50") so no cents are lost on the way.
    body: JSON.stringify({
      customerId: Number(customerId),
      recipientId: Number(recipientId),
      amount,
    }),
  });
}

export function getTransfer(id) {
  return request(`/transfers/${encodeURIComponent(id)}`);
}

export function cancelTransfer(id) {
  return request(`/transfers/${encodeURIComponent(id)}/cancel`, { method: "PATCH" });
}

export function listCustomerTransfers(customerId, status) {
  const query = status ? `?status=${encodeURIComponent(status)}` : "";
  return request(`/customers/${encodeURIComponent(customerId)}/transfers${query}`);
}

export function checkHealth() {
  return request("/health");
}
