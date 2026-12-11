export async function readWithRetry(url, options) {
  try {
    const response = await fetch(url, options);
    if (![502, 503, 504].includes(response.status)) return response;
  } catch (error) {
    if (!(error instanceof TypeError)) throw error;
  }

  await new Promise(resolve => setTimeout(resolve, 200));
  return fetch(url, options);
}
