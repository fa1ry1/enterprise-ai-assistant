import client from './client';
import type { AuthResponse, LoginRequest, RegisterRequest, User } from '@/types/user';

export async function login(data: LoginRequest): Promise<AuthResponse> {
  const response = await client.post<AuthResponse>('/auth/login', data);
  return response.data;
}

export async function register(data: RegisterRequest): Promise<AuthResponse> {
  const response = await client.post<AuthResponse>('/auth/register', data);
  return response.data;
}

export async function getMe(): Promise<User> {
  const response = await client.get<User>('/auth/me');
  return response.data;
}

export async function refreshToken(refresh_token: string): Promise<AuthResponse> {
  const response = await client.post<AuthResponse>('/auth/refresh', { refresh_token });
  return response.data;
}

export async function updateProfile(data: {
  full_name?: string;
  current_password?: string;
  new_password?: string;
}): Promise<User> {
  const response = await client.put<User>('/auth/me', data);
  return response.data;
}
