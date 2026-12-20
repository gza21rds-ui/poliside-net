const BLOCKED_PREFIXES = [
  '/scripts/',
  '/insight/drafts/',
  '/insight/newsletters/',
];

const BLOCKED_EXACT = new Set([
  '/insight/data/topic_queue.json',
  '/insight/data/x_post_queue.json',
  '/insight/data/x_post_history.json',
]);

export async function onRequest(context) {
  const { pathname } = new URL(context.request.url);
  const lower = pathname.toLowerCase();

  if (
    BLOCKED_EXACT.has(lower) ||
    BLOCKED_PREFIXES.some((prefix) => lower.startsWith(prefix))
  ) {
    return new Response('Not Found', {
      status: 404,
      headers: {
        'Content-Type': 'text/plain; charset=utf-8',
        'X-Robots-Tag': 'noindex, nofollow',
        'Cache-Control': 'no-store',
      },
    });
  }

  return context.next();
}
