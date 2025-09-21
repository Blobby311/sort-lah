import React from "react";
import ReactDOM from "react-dom/client";
import { ChakraProvider, Container, defaultSystem } from "@chakra-ui/react";
import { createBrowserRouter, RouterProvider } from "react-router-dom";
import App from "./App";
import Home from "./pages/Home";
import Wizard from "./pages/Wizard";
import Result from "./pages/Result";
import "./index.css";

// Using defaultSystem for Chakra UI v3

const router = createBrowserRouter([
  { path: "/", element: <App />, children: [
    { index: true, element: <Home /> },
    { path: "wizard/:category", element: <Wizard /> },
    { path: "result", element: <Result /> },
  ]},
]);

ReactDOM.createRoot(document.getElementById("root")!).render(
  <React.StrictMode>
    <ChakraProvider value={defaultSystem}>
      <Container maxW="container.md" p={0} minH="100%">
        <RouterProvider router={router} />
      </Container>
    </ChakraProvider>
  </React.StrictMode>
);
