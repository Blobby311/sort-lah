import { Box, Flex } from "@chakra-ui/react";
import { Outlet } from "react-router-dom";

export default function App() {
  return (
    <Flex direction="column" minH="100%">
      <Box as="header" borderBottom="1px" borderColor="gray.200" bg="white" />
      <Box as="main" flex="1" maxW="container.md" mx="auto" p={4}>
        <Outlet />
      </Box>
      <Box as="footer" maxW="container.md" mx="auto" p={4} fontSize="xs" color="gray.500" textAlign="center">
        Built for hackathon – demo only.
      </Box>
    </Flex>
  );
}
