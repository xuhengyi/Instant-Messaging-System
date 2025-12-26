import { configureStore, Action } from "@reduxjs/toolkit";
import { ThunkAction } from "redux-thunk";
import authReducer from "./auth";

const localStorageMiddleware = (store: any) => (next: any) => (action: any) => {
  const result = next(action);
  localStorage.setItem("reduxState", JSON.stringify(store.getState()));
  return result;
};

const preloadedState = typeof window !== "undefined" && localStorage.getItem("reduxState")
  ? JSON.parse(localStorage.getItem("reduxState") || "{}")
  : {};

const store = configureStore({
  reducer: {
    auth: authReducer,
  },
  preloadedState,
  middleware: (getDefaultMiddleware) => getDefaultMiddleware().concat(localStorageMiddleware),
});

export type RootState = ReturnType<typeof store.getState>;
export type AppDispatch = typeof store.dispatch;
export type AppThunk = ThunkAction<void, RootState, null, Action<string>>;

export const getToken = (state: RootState, userId?: number) => {
  const user = state.auth.users.find((user) => user.id === userId);
  return user ? user.token : "";
};

export const getName = (state: RootState, userId?: number) => {
  const user = state.auth.users.find((user) => user.id === userId);
  return user ? user.name : "";
};

export default store;
