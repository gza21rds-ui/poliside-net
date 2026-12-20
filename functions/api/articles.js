export async function onRequestGet(context) {
  const url = new URL(context.request.url);
  const rawLimit = parseInt(url.searchParams.get('limit') || '50', 10);
  const limit = Number.isFinite(rawLimit) ? Math.min(Math.max(rawLimit, 1), 100) : 50;

  const apiKey = context.env?.MICROCMS_API_KEY;
  if (!apiKey) {
    return new Response(JSON.stringify({ data: [] }), {
      status: 200,
      headers: { 'Content-Type': 'application/json;charset=UTF-8' },
    });
  }

  const microCmsUrl = `https://poliside.microcms.io/api/v1/poliside?limit=${limit}`;

  const response = await fetch(microCmsUrl, {
    headers: {
      'X-MICROCMS-API-KEY': apiKey,
    },
  });

  const data = await response.json();
  
  if (!data.contents) {
    return new Response(JSON.stringify({ data: [] }), { status: 200, headers: { 'Content-Type': 'application/json' } });
  }

  const fallbackImages = {
    'mindset-for-beginners': '/images/insight/political_mindset.jpg',
    'sns-basic-rules': '/images/insight/sns_rules.jpg',
    'how-to-build-kouenkai': '/images/insight/community_connection.jpg'
  };

  // Format the data to match what main.js expects
  const formattedData = {
    data: data.contents.map(item => {
      const slug = item.slug || item.id;
      let thumbUrl = item.thumbnail ? item.thumbnail.url : null;
      if (!thumbUrl && fallbackImages[slug]) {
        thumbUrl = fallbackImages[slug];
      }
      return {
        id: item.id,
        title: item.title || '無題',
        slug: slug,
        category: item.category || 'その他',
        lead: item.lead || '',
        content: item.content || '',
        published_at: item.publishedAt,
        thumbnail: thumbUrl,
        published: true
      };
    })
  };

  return new Response(JSON.stringify(formattedData), {
    headers: {
      'Content-Type': 'application/json;charset=UTF-8',
      'Cache-Control': 's-maxage=60, stale-while-revalidate=300'
    }
  });
}
