import { createSlice, current, PayloadAction } from "@reduxjs/toolkit";

interface AuthState {
    users: {
        token: string;
        name: string;
        id: number;
    }[];
}

const initialState: AuthState = {
    users: [],
};

export const authSlice = createSlice({
    name: "auth",
    initialState,
    reducers: {
        putUser: (state, action: PayloadAction<{ id: number; token: string; name: string }>) => {
            const user = state.users.find((user) => user.id === action.payload.id);
            if (user) {
              user.token = action.payload.token;
              user.name = action.payload.name;
            }
            else{
                state.users.push(action.payload);
            }
        },
        setToken: (state, action: PayloadAction<{ token: string; userId: number }>) => {
            const user = state.users.find((user) => user.id === action.payload.userId);
            if (user) {
              user.token = action.payload.token;
            }
        },
        setName: (state, action: PayloadAction<{ name: string; userId: number }>) => {
            const user = state.users.find((user) => user.id === action.payload.userId);
            if (user) {
              user.name = action.payload.name;
            }
        },
        deleteUser: (state, action: PayloadAction<number>) => {
            state.users = state.users.filter((user) => user.id !== action.payload);
        },
        resetAuth: (state) => {
            state.users = [];
        },
    },
});

export const { setToken, setName, putUser, deleteUser, resetAuth } = authSlice.actions;
export default authSlice.reducer;
