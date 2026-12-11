// The API sends money as a string like "103.00". We show it as-is with a
// currency label, and never turn it into a JavaScript number (floats lose cents).
export default function Money({ value }) {
  return <span>USD {value}</span>;
}
