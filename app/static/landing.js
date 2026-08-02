document.querySelectorAll("img[data-fallback-src]").forEach((image) => {
  const useFallback = () => {
    const fallback = image.dataset.fallbackSrc;
    if (fallback && image.getAttribute("src") !== fallback) {
      image.setAttribute("src", fallback);
    }
  };
  image.addEventListener("error", useFallback);
  if (image.complete && image.naturalWidth === 0) useFallback();
});
