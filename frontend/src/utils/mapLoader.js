/**
 * Resilient Dynamic Loader for Google Maps JavaScript SDK.
 * 
 * Complies with PETA-JKN Rules:
 * 1. Uses browser-restricted key from VITE_GOOGLE_MAPS_BROWSER_KEY (zero hardcoded secrets).
 * 2. Graceful fallback when key is not configured or network error occurs.
 * 3. Prevents duplicate script injection with singleton Promise.
 */

let loadPromise = null;

export function getBrowserApiKey() {
  const envKey = import.meta.env.VITE_GOOGLE_MAPS_BROWSER_KEY;
  if (envKey && envKey.trim() !== '' && !envKey.startsWith('YOUR_')) {
    return envKey.trim();
  }
  return '';
}

export function getGoogleMapId() {
  const mapId = import.meta.env.VITE_GOOGLE_MAP_ID;
  if (!mapId || mapId.trim() === '') {
    return 'DEMO_MAP_ID';
  }
  return mapId.trim();
}

export function loadGoogleMaps() {
  // If already loaded on window, resolve immediately
  if (typeof window !== 'undefined' && window.google && window.google.maps && typeof window.google.maps.Map === 'function') {
    return Promise.resolve(window.google.maps);
  }

  // Return existing in-flight promise if one is already loading
  if (loadPromise) {
    return loadPromise;
  }

  loadPromise = new Promise((resolve, reject) => {
    if (typeof window === 'undefined') {
      return reject(new Error('Browser window environment required.'));
    }

    const apiKey = getBrowserApiKey();
    if (!apiKey) {
      return reject(new Error('KEY_NOT_CONFIGURED'));
    }

    const callbackName = '__petaJknGoogleMapsInit';

    const checkAndResolve = async () => {
      if (window.google?.maps?.importLibrary) {
        try {
          await Promise.all([
            window.google.maps.importLibrary("maps"),
            window.google.maps.importLibrary("marker")
          ]);
        } catch (e) {}
      }

      let attempts = 0;
      const interval = setInterval(() => {
        attempts++;
        if (window.google && window.google.maps && typeof window.google.maps.Map === 'function') {
          clearInterval(interval);
          clearTimeout(timeoutId);
          try { delete window[callbackName]; } catch (e) {}
          resolve(window.google.maps);
        } else if (attempts > 50) {
          clearInterval(interval);
          if (window.google && window.google.maps && typeof window.google.maps.Map === 'function') {
            resolve(window.google.maps);
          } else {
            reject(new Error('TIMEOUT_LOADING_MAPS_CONSTRUCTOR'));
          }
        }
      }, 50);
    };

    window[callbackName] = () => {
      checkAndResolve();
    };

    const timeoutId = setTimeout(() => {
      try { delete window[callbackName]; } catch (e) {}
      reject(new Error('TIMEOUT_LOADING_MAPS'));
    }, 12000);

    // Check if script tag already exists in DOM
    const existingScript = document.querySelector('script[src*="maps.googleapis.com/maps/api/js"]');
    if (existingScript) {
      checkAndResolve();
      return;
    }

    const script = document.createElement('script');
    script.type = 'text/javascript';
    script.src = `https://maps.googleapis.com/maps/api/js?key=${encodeURIComponent(apiKey)}&v=weekly&libraries=places,geometry,marker&loading=async&callback=${callbackName}`;
    script.async = true;
    script.defer = true;

    script.onload = () => {
      checkAndResolve();
    };

    script.onerror = (err) => {
      clearTimeout(timeoutId);
      try { delete window[callbackName]; } catch (e) {}
      loadPromise = null; // Allow retry on failure
      reject(new Error('FAILED_TO_LOAD_MAPS_SCRIPT'));
    };

    document.head.appendChild(script);
  });

  return loadPromise;
}
