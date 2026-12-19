const API_URL = (
  import.meta.env.VITE_API_URL ||
  "https://fclp0middf.execute-api.ap-southeast-2.amazonaws.com"
).replace(/\/+$/, "");

/**
 * One call for every search mode.
 *   findGrounds({ query: "Pune" })                          city, top grounds
 *   findGrounds({ query: "Brabourne Stadium Mumbai ..." })  one ground
 *   findGrounds({ latitude, longitude })                    GPS, best 3 nearby
 */
export async function findGrounds(
  { query, latitude, longitude },
  signal
) {
  const params = new URLSearchParams();

  if (query) {
    params.set("q", query);
  } else {
    params.set("lat", String(latitude));
    params.set("lon", String(longitude));
  }

  const response = await fetch(`${API_URL}/find?${params}`, {
    signal,
  });

  let data = null;

  try {
    data = await response.json();
  } catch {
    data = null;
  }

  if (!response.ok || !data?.ok) {
    throw new Error(
      data?.error ||
        "Unable to find cricket grounds. Please try again."
    );
  }

  if (!Array.isArray(data.results)) {
    throw new Error("Invalid ground search response.");
  }

  return data;
}