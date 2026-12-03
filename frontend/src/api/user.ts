import { get, post, put } from './http'
import type { UserInfo } from '../types'

// 创建用户所需的数据
export type CreateUserInput = Omit<UserInfo, 'id'>

// 修改用户所需的数据
export type UpdateUserInput = Partial<CreateUserInput>

// 创建用户
export function createUser(data: CreateUserInput) {
  return post<UserInfo>('/users', data)
}

// 查询用户
export function getUser(userId: number) {
  return get<UserInfo>(`/users/${userId}`)
}

// 修改用户
export function updateUser(
  userId: number,
  data: UpdateUserInput
) {
  return put<UserInfo>(`/users/${userId}`, data)
}