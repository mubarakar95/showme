import { forwardRef, useImperativeHandle, useRef } from "react";
import { StyleSheet } from "react-native";
import { WebView } from "react-native-webview";

import { usePage, type PageHandle, type PageProps } from "./usePage";

const BASE = "https://localhost/";       // a secure origin, which workers and WebAssembly want; nothing is fetched from it

/** One of our own pages inside the app. It can't navigate: links in it lead nowhere. EmbeddedPage.web.tsx is the browser's version. */
export const EmbeddedPage = forwardRef<PageHandle, PageProps>(({ page, onMessage, onError }, ref) => {
  const web = useRef<WebView<object>>(null), html = usePage(page, onError);
  useImperativeHandle(ref, () => ({ post: (m) => web.current?.injectJavaScript(`window.receive?.(${JSON.stringify(m)});true;`) }), []);
  if (!html) return null;
  return (
    <WebView<object>
      ref={web} source={{ html, baseUrl: BASE }} style={styles.page} originWhitelist={["*"]} scrollEnabled={false} bounces={false} overScrollMode="never"
      setSupportMultipleWindows={false} allowsLinkPreview={false} textInteractionEnabled={false} webviewDebuggingEnabled={__DEV__}
      onShouldStartLoadWithRequest={({ url }) => url === BASE || url.startsWith("about:")}
      onMessage={(e) => onMessage(JSON.parse(e.nativeEvent.data))}
      onError={(e) => onError?.(e.nativeEvent.description)}
      onContentProcessDidTerminate={() => web.current?.reload()}
      onRenderProcessGone={() => onError?.("The picture ran out of memory.")}
    />
  );
});

const styles = StyleSheet.create({ page: { flex: 1, backgroundColor: "transparent" } });
