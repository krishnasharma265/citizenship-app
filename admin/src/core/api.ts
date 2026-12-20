import axios from "axios";
import { z } from "zod";

export const api = axios.create({
  baseURL: "/api/v1/",
  timeout: 12000,
  withCredentials: true,
  headers: { Accept: "application/json" },
});
export class Problem extends Error {
  constructor(
    public status: number,
    public code?: string,
  ) {
    super(
      status === 401
        ? "Your session expired. Sign in again."
        : status === 403
          ? "Access denied. Check your staff permissions."
          : status === 429
            ? "Too many requests. Please wait before trying again."
            : status === 0
              ? "Connection unavailable. Check your network and retry."
              : "The service could not complete your request.",
    );
  }
}
export async function request<T>(
  path: string,
  schema: z.ZodType<T>,
  options: {
    token?: string;
    signal?: AbortSignal;
    method?: "POST" | "DELETE";
    csrf?: string;
    body?: unknown;
    params?: Record<string, string | number | undefined>;
  } = {},
): Promise<T> {
  if (
    !/^(?:auth\/[a-z]+|admin\/(?:me|users(?:\/[a-f0-9-]{36})?|(?:analytics|events)(?:\/export)?|imports(?:\/(?:preview|execute))?|legal(?:\/[a-f0-9-]{36}\/impact)?|reviews(?:\/[a-f0-9-]{36})?|learning|questions|specifications|content\/(?:import|[a-f0-9-]{36}(?:\/actions)?)))$/.test(
      path,
    )
  )
    throw new Problem(400);
  try {
    const { data } = await api.request<unknown>({
      url: path,
      method: options.method ?? "GET",
      signal: options.signal,
      data: options.body,
      params: options.params,
      headers: {
        ...(options.body instanceof Blob
          ? { "Content-Type": options.body.type }
          : {}),
        ...(options.token ? { Authorization: "Bearer " + options.token } : {}),
        ...(options.csrf ? { "X-CSRF-Token": options.csrf } : {}),
      },
    });
    return schema.parse(data);
  } catch (error) {
    if (axios.isCancel(error))
      throw new DOMException("Cancelled", "AbortError");
    throw new Problem(
      axios.isAxiosError(error) ? (error.response?.status ?? 0) : 502,
      axios.isAxiosError(error) ? error.response?.data?.code : undefined,
    );
  }
}
