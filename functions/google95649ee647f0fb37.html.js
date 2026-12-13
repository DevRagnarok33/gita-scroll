// Google Search Console ownership file. Served by a function because Cloudflare Pages redirects static *.html files
// to the address without .html, and Google wants the exact address. Keep this file, or the site stops being verified.
export const onRequest = () => new Response('google-site-verification: google95649ee647f0fb37.html',
  { headers: { 'content-type': 'text/html; charset=utf-8' } });
