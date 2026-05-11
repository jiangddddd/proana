import { reactive } from "vue";
import { clearSelectedPortfolioId } from "./workspace";

const TOKEN_KEY = "proana_token";
const USER_KEY = "proana_user";

export const authState = reactive({
  token: localStorage.getItem(TOKEN_KEY) || "",
  user: (() => {
    const raw = localStorage.getItem(USER_KEY);
    return raw ? JSON.parse(raw) : null;
  })()
});

export function setAuthSession({ token, user }) {
  authState.token = token;
  authState.user = user;
  localStorage.setItem(TOKEN_KEY, token);
  localStorage.setItem(USER_KEY, JSON.stringify(user));
}

export function clearAuthSession() {
  authState.token = "";
  authState.user = null;
  localStorage.removeItem(TOKEN_KEY);
  localStorage.removeItem(USER_KEY);
  clearSelectedPortfolioId();
}

export function getAuthToken() {
  return authState.token;
}

export function isAuthenticated() {
  return Boolean(authState.token);
}
