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

export async function getNearbyGrounds(
  latitude,
  longitude,
  signal
) {
  const params = new URLSearchParams({
    lat: String(latitude),
    lon: String(longitude),
  });

  const response = await fetch(
    `${API_URL}/nearby?${params}`,
    { signal }
  );

  if (!response.ok) {
    throw new Error(
      "Unable to discover nearby cricket grounds."
    );
  }

  const data = await response.json();

  if (!data.ok || !Array.isArray(data.results)) {
    throw new Error("Invalid nearby grounds response.");
  }

  return data;
}