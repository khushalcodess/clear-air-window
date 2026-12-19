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

async function request(path, params = {}, signal) {
  const query = new URLSearchParams();

  Object.entries(params).forEach(([key, value]) => {
    if (
      value !== undefined &&
      value !== null &&
      value !== ""
    ) {
      query.set(key, String(value));
    }
  });

  const url = `${API_URL}${path}${
    query.size ? `?${query.toString()}` : ""
  }`;

  const response = await fetch(url, {
    method: "GET",
    headers: {
      Accept: "application/json",
    },
    signal,
  });

  let data;

  try {
    data = await response.json();
  } catch {
    throw new Error(
      `Invalid API response (${response.status})`
    );
  }

  if (!response.ok || data.ok === false) {
    throw new Error(
      data.error ||
      data.message ||
      `Request failed (${response.status})`
    );
  }

  return data;
}

export function checkHealth(signal) {
  return request("/health", {}, signal);
}

export function searchGrounds(query, signal) {
  return request(
    "/search",
    { q: query },
    signal
  );
}

export function getNearbyGrounds(
  latitude,
  longitude,
  signal
) {
  return request(
    "/nearby",
    {
      lat: latitude,
      lon: longitude,
    },
    signal
  );
}

export function compareGrounds(
  {
    location,
    latitude,
    longitude,
    radius = 10,
  },
  signal
) {
  return request(
    "/compare-grounds",
    {
      location,
      lat: latitude,
      lon: longitude,
      radius,
    },
    signal
  );
}

export function getLocationRecommendation(
  latitude,
  longitude,
  name,
  signal
) {
  return request(
    "/recommend-location",
    {
      lat: latitude,
      lon: longitude,
      name,
    },
    signal
  );
}

export function getGroundRecommendation(
  groundId,
  signal
) {
  return request(
    "/recommend",
    {
      ground_id: groundId,
    },
    signal
  );
}