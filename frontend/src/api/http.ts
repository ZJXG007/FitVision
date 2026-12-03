// REST API 基础请求模块

const API_BASE_URL = (
  import.meta.env.VITE_API_BASE_URL || '/api'
).replace(/\/+$/, '')

// 自定义接口异常
export class ApiError extends Error {
  status: number
  code: string

  constructor(status: number, code: string, message: string) {
    super(message)
    this.name = 'ApiError'
    this.status = status
    this.code = code
  }
}

// 通用 HTTP 请求
export async function request<T>(
  path: string,
  options: RequestInit = {}
): Promise<T> {
  const headers = new Headers(options.headers)

  if (options.body && !headers.has('Content-Type')) {
    headers.set('Content-Type', 'application/json')
  }

  const response = await fetch(
    `${API_BASE_URL}${path}`,
    {
      ...options,
      headers
    }
  )

  const text = await response.text()

  let data: any = null

  if (text) {
    try {
      data = JSON.parse(text)
    } catch {
      throw new ApiError(
        response.status,
        'INVALID_RESPONSE',
        '服务器返回了非 JSON 数据'
      )
    }
  }

  if (!response.ok) {
    throw new ApiError(
      response.status,
      data?.error?.code || 'HTTP_ERROR',
      data?.error?.message || `请求失败：${response.status}`
    )
  }

  return data as T
}

// GET：查询数据
export function get<T>(path: string): Promise<T> {
  return request<T>(path, {
    method: 'GET'
  })
}

// POST：新增数据
export function post<T>(
  path: string,
  body: unknown
): Promise<T> {
  return request<T>(path, {
    method: 'POST',
    body: JSON.stringify(body)
  })
}

// PUT：修改数据
export function put<T>(
  path: string,
  body: unknown
): Promise<T> {
  return request<T>(path, {
    method: 'PUT',
    body: JSON.stringify(body)
  })
}

// DELETE：删除数据
export function del<T>(path: string): Promise<T> {
  return request<T>(path, {
    method: 'DELETE'
  })
}