function removeTrailingSlashes(value) {
  let end = value.length;

  while (end > 0 && value[end - 1] === "/") {
    end--;
  }

  return value.slice(0, end);
}

const API_URL = removeTrailingSlashes(
  import.meta.env.VITE_API_URL ||
  "https://fclp0middf.execute-api.ap-southeast-2.amazonaws.com"
);

/**
 * One call for every search mode.
 *   findGrounds({ query: "Pune" })
 *   findGrounds({ query: "Brabourne Stadium Mumbai ..." })
 *   findGrounds({ latitude, longitude })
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

  let data;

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