import Head from "next/head";
import "../styles/globals.css";
import type { AppProps } from "next/app";
import store from "../redux/store";
import { Provider } from "react-redux";

// eslint-disable-next-line @typescript-eslint/naming-convention
const App = ({ Component, pageProps }: AppProps) => {
    return (
        <>
            <Head>
                <title>Instant Message System</title>
                <meta name="viewport" content="width=device-width, initial-scale=1" />
            </Head>
            <div style={{ padding: 0 }}>
                <Component {...pageProps} />
            </div>
        </>
    );
};

export default function AppWrapper(props: AppProps) {
    return (
        <Provider store={store}>
            <App {...props} />
        </Provider>
    );
}
