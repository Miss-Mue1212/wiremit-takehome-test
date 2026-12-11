"use client";

import { useState } from "react";
import { createTransfer } from "../lib/api";
import Money from "./Money";

export default function CreateTransferForm({ onCreated }) {
  const [form, setForm] = useState({ customerId: "1", recipientId: "1", amount: "" });
  const [error, setError] = useState("");
  const [created, setCreated] = useState(null);
  const [submitting, setSubmitting] = useState(false);

  function update(field) {
    return (event) => setForm({ ...form, [field]: event.target.value });
  }

  async function handleSubmit(event) {
    event.preventDefault(); // stop the browser reloading the page
    setError("");
    setCreated(null);
    setSubmitting(true);
    try {
      // The API does all the validation; we just show its message if it says no.
      const transfer = await createTransfer(form);
      setCreated(transfer);
      setForm({ ...form, amount: "" });
      onCreated(transfer);
    } catch (err) {
      setError(err.message);
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <section className="card">
      <h2>Send money</h2>
      <form onSubmit={handleSubmit}>
        <label>
          Customer ID
          <input type="number" min="1" value={form.customerId} onChange={update("customerId")} />
        </label>
        <label>
          Recipient ID
          <input type="number" min="1" value={form.recipientId} onChange={update("recipientId")} />
        </label>
        <label>
          Amount (USD)
          <input
            type="text"
            inputMode="decimal"
            placeholder="e.g. 100.00"
            value={form.amount}
            onChange={update("amount")}
          />
        </label>
        <button type="submit" disabled={submitting}>
          {submitting ? "Sending…" : "Create transfer"}
        </button>
      </form>

      {error && <p className="error">{error}</p>}
      {created && (
        <p className="success">
          Transfer #{created.id} created: <Money value={created.amount} /> + fee{" "}
          <Money value={created.fee} /> = <strong><Money value={created.total} /></strong>
        </p>
      )}
    </section>
  );
}
