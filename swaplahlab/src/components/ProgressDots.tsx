import { Box, HStack } from "@chakra-ui/react";
export default function ProgressDots({ step }: { step: number }) {
  return (
    <HStack gap={2} my={2}>
      {[1,2,3].map(i => (
        <Box key={i} h="8px" w="24px" rounded="full" bg={i<=step ? "blue.600" : "gray.300"} />
      ))}
    </HStack>
  );
}
