declare module "react-hook-form" {
  import * as React from "react"

  export type FieldPath<TFieldValues extends FieldValues> = string & keyof TFieldValues
  export type FieldValues = Record<string, any>

  export type ControllerProps<
    TFieldValues extends FieldValues = FieldValues,
    TName extends FieldPath<TFieldValues> = FieldPath<TFieldValues>,
  > = {
    name: TName
    control?: Control<TFieldValues>
    render: (props: { field: ControllerRenderProps<TFieldValues, TName>; fieldState: ControllerFieldState; formState: FormState<TFieldValues> }) => React.ReactElement
    rules?: Omit<RegisterOptions<TFieldValues, TName>, "valueAsNumber" | "valueAsDate" | "setValueAs" | "disabled">
    shouldUnregister?: boolean
    defaultValue?: any
    disabled?: boolean
  }

  export interface ControllerRenderProps<
    TFieldValues extends FieldValues = FieldValues,
    TName extends FieldPath<TFieldValues> = FieldPath<TFieldValues>,
  > {
    onChange: (...event: any[]) => void
    onBlur: () => void
    value: any
    name: TName
    ref: React.Ref<any>
  }

  export interface ControllerFieldState {
    isDirty: boolean
    isTouched: boolean
    invalid: boolean
    error?: FieldError
  }

  export interface FieldError {
    type: string
    message?: string
    ref?: any
  }

  export interface FormState<TFieldValues extends FieldValues> {
    isDirty: boolean
    isSubmitting: boolean
    isSubmitted: boolean
    submitCount: number
    touchedFields: Partial<Readonly<Record<keyof TFieldValues, boolean>>>
    errors: FieldErrors<TFieldValues>
    isValid: boolean
    isLoading: boolean
    isValidating: boolean
  }

  export type FieldErrors<TFieldValues extends FieldValues = FieldValues> = Partial<Record<keyof TFieldValues, FieldError>>

  export interface UseFormReturn<TFieldValues extends FieldValues = FieldValues> {
    register: any
    unregister: any
    control: Control<TFieldValues>
    handleSubmit: any
    watch: any
    getValues: any
    setValue: any
    reset: any
    trigger: any
    formState: FormState<TFieldValues>
    setError: any
    clearErrors: any
    setFocus: any
    getFieldState: (name: FieldPath<TFieldValues>, formState?: FormState<TFieldValues>) => ControllerFieldState
  }

  export interface Control<TFieldValues extends FieldValues = FieldValues> {
    _defaultValues: any
    _options: any
    _formState: FormState<TFieldValues>
    _fields: any
    _formValues: any
  }

  export type UseFormProps<TFieldValues extends FieldValues = FieldValues> = {
    mode?: "onBlur" | "onChange" | "onSubmit" | "onTouched" | "all"
    reValidateMode?: "onBlur" | "onChange" | "onSubmit"
    defaultValues?: any
    values?: any
    errors?: any
    resolver?: any
    context?: any
    criteriaMode?: "firstError" | "all"
    shouldFocusError?: boolean
    delayError?: number
    shouldUseNativeValidation?: boolean
    shouldUnregister?: boolean
    progressive?: boolean
  }

  export type UseFormWatch<TFieldValues extends FieldValues> = {
    (): TFieldValues
    (name: FieldPath<TFieldValues>): any
    (names: FieldPath<TFieldValues>[]): any[]
  }

  export function useForm<TFieldValues extends FieldValues = FieldValues>(props?: UseFormProps<TFieldValues>): UseFormReturn<TFieldValues>
  export function useFormContext<TFieldValues extends FieldValues = FieldValues>(): UseFormReturn<TFieldValues>
  export function useWatch<TFieldValues extends FieldValues = FieldValues>(props?: { control?: Control<TFieldValues>; name?: FieldPath<TFieldValues>; defaultValue?: any; disabled?: boolean }): any
  export function useController<TFieldValues extends FieldValues = FieldValues>(props: { control?: Control<TFieldValues>; name: FieldPath<TFieldValues> }): { field: ControllerRenderProps<TFieldValues>; fieldState: ControllerFieldState; formState: FormState<TFieldValues> }

  export const Controller: <TFieldValues extends FieldValues = FieldValues, TName extends FieldPath<TFieldValues> = FieldPath<TFieldValues>>(props: ControllerProps<TFieldValues, TName>) => React.ReactElement
  export const FormProvider: React.FC<{ children: React.ReactNode } & any>

  export type RegisterOptions<TFieldValues extends FieldValues = FieldValues, TName extends FieldPath<TFieldValues> = FieldPath<TFieldValues>> = {
    required?: string | { value: boolean; message: string }
    min?: { value: number; message: string }
    max?: { value: number; message: string }
    minLength?: { value: number; message: string }
    maxLength?: { value: number; message: string }
    pattern?: { value: RegExp; message: string }
    validate?: any
  }
}
