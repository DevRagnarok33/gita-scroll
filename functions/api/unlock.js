// POST /api/unlock: logs that a reader confirmed the Rs 101 UPI payment and unlocked the real-life meanings.
// The site can't see UPI payments, so compare this count with the Rs 101 payments in your UPI app:
// npx wrangler d1 execute gita-notes --remote --command "SELECT at, country FROM unlocks ORDER BY id DESC LIMIT 50"
export async function onRequestPost({ request, env }) {
  await env.NOTES.prepare('INSERT INTO unlocks (at, country) VALUES (?, ?)').bind(new Date().toISOString(), request.cf?.country || '').run();
  return new Response(null, { status: 204 });
}
