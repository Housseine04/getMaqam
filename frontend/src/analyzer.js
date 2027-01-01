const ADDRESS = 'https://getmaqam.169-58-20-63.sslip.io/analyze-audio';
const NO_ANSWER = 'The analysis server did not answer. Try again in a moment.';

/* The answer for a take. A busy analyzer is asked again for about a minute.
   `again` tells whether the same take may work later. */
export async function analyze(sound, tries = 6) {
  const body = new FormData();
  body.append('file', sound, 'recording');
  try {
    const response = await fetch(ADDRESS, { method: 'POST', body });
    if (response.status === 503 && tries > 1) {
      const seconds = response.headers.get('Retry-After') ?? 10;
      await new Promise(resolve => setTimeout(resolve, 1000 * seconds));
      return analyze(sound, tries - 1);
    }
    return { ...await response.json(), again: response.status >= 500 };
  } catch {
    return { status: 'error', message: NO_ANSWER, again: true };
  }
}
