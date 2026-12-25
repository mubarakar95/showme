import { router } from "expo-router";

export const back = () => (router.canGoBack() ? router.back() : router.replace("/"));

/** How high the row of buttons at the top of a screen is. */
export const BAR = 64;
