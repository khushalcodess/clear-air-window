export function getCurrentLocation() {
  return new Promise((resolve, reject) => {
    if (!navigator.geolocation) {
      reject(
        new Error("Location is not supported by this browser.")
      );
      return;
    }

    navigator.geolocation.getCurrentPosition(
      (position) => {
        resolve({
          latitude: position.coords.latitude,
          longitude: position.coords.longitude,
          accuracy: position.coords.accuracy,
        });
      },

      (error) => {
        const messages = {
          1: "Location permission denied. Please search manually.",
          2: "Your current location is unavailable.",
          3: "Location request timed out. Please try again.",
        };

        reject(
          new Error(
            messages[error.code] ||
              "Unable to detect your location."
          )
        );
      },

      {
        enableHighAccuracy: false,
        timeout: 15000,
        maximumAge: 60000,
      }
    );
  });
}