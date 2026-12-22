import { createContext, useContext } from 'react'
import type { Todo } from '@/types/api'

/** What is waiting for the gym. The dashboard loads it once; pages call changed() after answering something. */
export const TodoContext = createContext<{ todo: Todo | null; changed: () => void }>({ todo: null, changed: () => {} })
export const useTodo = () => useContext(TodoContext).todo
export const useTodoChanged = () => useContext(TodoContext).changed
