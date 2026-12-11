"use client";

import { useState } from "react";
import { getTransfer } from "../lib/api";
import Money from "./Money";
import StatusBadge from "./StatusBadge";

export default function TransferLookup() {
  const [id, setId] = useState("");
  const [transfer, setTransfer] = useState(null);
  const [error, setError] = useState("");

  async function handleSubmit(event) {
    event.preventDefault();
    setError("");
    setTransfer(null);
    try {
      setTransfer(await getTransfer(id));
    } catch (err) {
      setError(err.message);
    }
  }

  return (
    <section className="card">
      <h2>Find a transfer</h2>
      <form onSubmit={handleSubmit}>
        <label>
          Transfer ID
          <input type="number" min="1" value={id} onChange={(e) => setId(e.target.value)} />
        </label>
        <button type="submit" disabled={!id}>Look up</button>
      </form>

      {error && <p className="error">{error}</p>}
      {transfer && (
        <dl className="details">
          <dt>ID</dt><dd>#{transfer.id}</dd>
          <dt>Status</dt><dd><StatusBadge status={transfer.status} /></dd>
          <dt>Customer</dt><dd>{transfer.customerId}</dd>
          <dt>Recipient</dt><dd>{transfer.recipientId}</dd>
          <dt>Amount</dt><dd><Money value={transfer.amount} /></dd>
          <dt>Fee</dt><dd><Money value={transfer.fee} /></dd>
          <dt>Total</dt><dd><strong><Money value={transfer.total} /></strong></dd>
          <dt>Created</dt><dd>{new Date(transfer.createdAt).toLocaleString()}</dd>
        </dl>
      )}
    </section>
  );
}
