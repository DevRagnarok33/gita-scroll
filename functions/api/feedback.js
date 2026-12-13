// POST /api/feedback: saves feedback from the Display sheet in the D1 database bound as NOTES (table "feedback").
// Read it with: npx wrangler d1 execute gita-notes --remote --command "SELECT * FROM feedback ORDER BY id DESC LIMIT 50"
const clean = (v, n) => String(v || '').replace(/[\u0000-\u001f]/g, ' ').trim().slice(0, n);
const KINDS = ['idea', 'problem', 'praise', 'other'];

export async function onRequestPost({ request, env }) {
  let d;
  try { d = await request.json(); } catch { return new Response('bad json', { status: 400 }); }
  if (d.web) return new Response(null, { status: 204 });  // the hidden field only bots fill in
  const msg = clean(d.msg, 1000);
  if (!msg) return new Response('empty', { status: 400 });
  const kind = KINDS.includes(d.kind) ? d.kind : 'other';
  const ua = request.headers.get('user-agent') || '';
  const device = /iPhone|iPad/.test(ua) ? 'iPhone/iPad' : /Android/.test(ua) ? 'Android' : /Windows/.test(ua) ? 'Windows' : /Mac/.test(ua) ? 'Mac' : 'Other';
  await env.NOTES.prepare('INSERT INTO feedback (at, kind, msg, contact, verse, lang, country, device) VALUES (?, ?, ?, ?, ?, ?, ?, ?)')
    .bind(new Date().toISOString(), kind, msg, clean(d.contact, 120), clean(d.verse, 12), clean(d.lang, 8), request.cf?.country || '', device).run();
  return new Response(null, { status: 204 });
}
