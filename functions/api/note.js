// POST /api/note: saves a supporter's note (from the Support sheet) in the D1 database bound as NOTES.
// Read them with: npx wrangler d1 execute gita-notes --remote --command "SELECT * FROM notes ORDER BY id DESC LIMIT 50"
const clean = (v, n) => String(v || '').replace(/[\u0000-\u001f]/g, ' ').trim().slice(0, n);

export async function onRequestPost({ request, env }) {
  let d;
  try { d = await request.json(); } catch { return new Response('bad json', { status: 400 }); }
  if (d.web) return new Response(null, { status: 204 });  // the hidden field only bots fill in
  const msg = clean(d.msg, 280), name = clean(d.name, 60), amount = clean(d.amount, 8).replace(/\D/g, '');
  const cid = clean(d.cid, 40).replace(/[^\w-]/g, '') || null;  // one id per note: later edits replace the earlier save
  if (!msg) return new Response('empty', { status: 400 });
  await env.NOTES.prepare('INSERT INTO notes (at, name, msg, amount, country, cid) VALUES (?, ?, ?, ?, ?, ?) ' +
    'ON CONFLICT(cid) DO UPDATE SET at = excluded.at, name = excluded.name, msg = excluded.msg, amount = excluded.amount')
    .bind(new Date().toISOString(), name, msg, amount, request.cf?.country || '', cid).run();
  return new Response(null, { status: 204 });
}
