import { renderHook, act } from '@testing-library/react'
import { useChat } from '../useChat'
import * as api from '@/lib/api'

// Mock fetchWithAuth
jest.mock('@/lib/api', () => ({
  fetchWithAuth: jest.fn()
}))

describe('useChat', () => {
  const mockSetMessages = jest.fn()
  const mockCreateNewConversation = jest.fn()
  const mockSaveMessage = jest.fn()
  const mockOnSpeak = jest.fn()
  const conversationIdRef = { current: 123 }

  const defaultProps = {
    botId: 1,
    botName: 'TestBot',
    conversationId: 123,
    conversationIdRef,
    setMessages: mockSetMessages,
    createNewConversation: mockCreateNewConversation,
    saveMessage: mockSaveMessage,
    onSpeak: mockOnSpeak
  }

  beforeEach(() => {
    jest.clearAllMocks()
  })

  it('initializes with loading false', () => {
    const { result } = renderHook(() => useChat(defaultProps))
    expect(result.current.loading).toBe(false)
  })

  it('handles empty message', async () => {
    const { result } = renderHook(() => useChat(defaultProps))
    
    await act(async () => {
      await result.current.sendMessage('  ')
    })

    expect(api.fetchWithAuth).not.toHaveBeenCalled()
  })

  it('sets loading true when sending message', async () => {
    // Mock a persistent response to keep loading true
    (api.fetchWithAuth as jest.Mock).mockReturnValue(new Promise(() => {}))

    const { result } = renderHook(() => useChat(defaultProps))
    
    act(() => {
      result.current.sendMessage('Hello')
    })

    expect(result.current.loading).toBe(true)
  })

  it('calls fetchWithAuth with correct parameters', async () => {
    (api.fetchWithAuth as jest.Mock).mockResolvedValue({
      ok: true,
      body: {
        getReader: () => ({
          read: jest.fn()
            .mockResolvedValueOnce({ done: false, value: new TextEncoder().encode('data: {"text": "Hello world"}\n') })
            .mockResolvedValueOnce({ done: false, value: new TextEncoder().encode('event: done\n') })
            .mockResolvedValueOnce({ done: true })
        })
      }
    })

    const { result } = renderHook(() => useChat(defaultProps))
    
    await act(async () => {
      await result.current.sendMessage('Hello')
    })

    expect(api.fetchWithAuth).toHaveBeenCalledWith(
      '/api/proxy/api/rag_llm',
      expect.objectContaining({
        method: 'POST',
        body: expect.stringContaining('"query":"Hello"')
      })
    )
  })

  it('handles API errors', async () => {
    (api.fetchWithAuth as jest.Mock).mockResolvedValue({
      ok: false,
      status: 500
    })

    const { result } = renderHook(() => useChat(defaultProps))
    
    await act(async () => {
      await result.current.sendMessage('Hello')
    })

    expect(mockSetMessages).toHaveBeenCalledWith(expect.any(Function))
    expect(result.current.loading).toBe(false)
  })
})
