// To the app: through the WebView on a phone, through the frame's own element in a browser.
export const post = (m) => {
  const s = JSON.stringify(m);
  if (window.ReactNativeWebView) window.ReactNativeWebView.postMessage(s); else window.frameElement?.receive?.(s);
};
