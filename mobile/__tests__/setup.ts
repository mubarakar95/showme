import "react-native-gesture-handler/jestSetup";

jest.mock("@react-native-async-storage/async-storage", () => require("@react-native-async-storage/async-storage/jest/async-storage-mock"));
jest.mock("react-native-reanimated", () => require("react-native-reanimated/mock"));
jest.mock("expo-keep-awake", () => ({ useKeepAwake: jest.fn() }));
jest.mock("expo-speech", () => ({ speak: jest.fn(), stop: jest.fn() }));
jest.mock("expo-haptics", () => ({ selectionAsync: async () => {}, notificationAsync: async () => {}, NotificationFeedbackType: {} }));
jest.mock("react-native-safe-area-context", () => require("react-native-safe-area-context/jest/mock").default);
