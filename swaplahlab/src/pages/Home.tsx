import {
    Box,
    Heading,
    Text,
    SimpleGrid,
    Button,
    VStack,
    HStack,
  } from "@chakra-ui/react";
  import { Link as RouterLink } from "react-router-dom";
  
  // quick emoji icons (no extra deps)
  const cats = [
    { id: "clothing", label: "Clothing", emoji: "👕" },
    { id: "pants", label: "Pants", emoji: "👖" },
    { id: "shoes", label: "Shoes", emoji: "👟" },
    { id: "accessories", label: "Accessories", emoji: "👜" },
  ];
  
  export default function Home() {
    const maroon = "maroon.500";
    const cardBg = "white";
    const muted = "gray.600";
  
    return (
      <VStack gap={8} align="stretch">
        {/* Centered title + subhead */}
        <VStack gap={2} pt={2}>
          <Heading
            size="xl"
            textAlign="center"
            color={maroon}
            letterSpacing="wide"
          >
            SwapLah!
          </Heading>
  
          {/* Headlines under the title */}
          <Text textAlign="center" color={muted} fontSize="md" maxW="600px">
            Trade your pre-loved items for instant vouchers. Scan, assess, and save — all in minutes.
          </Text>
  
          {/* How it works */}
          <Box
            borderWidth="1px"
            borderColor="maroon.100"
            bg={cardBg}
            rounded="xl"
            p={4}
            w="100%"
          >
             <HStack gap={6} justify="center" wrap="wrap">
              <StepBadge num="1" text="Pick a category" />
              <StepBadge num="2" text="Follow camera steps" />
              <StepBadge num="3" text="AI evaluates" />
              <StepBadge num="4" text="Get your voucher" />
            </HStack>
          </Box>
        </VStack>
  
        {/* Big centered grid in the middle */}
        <Box flex="1" display="flex" alignItems="center" justifyContent="center" minH="45vh">
           <SimpleGrid columns={{ base: 2, md: 2 }} gap={4}>
            {cats.map((c) => (
              <RouterLink key={c.id} to={`/wizard/${c.id}`}>
                <Button
                  size="lg"
                  variant="outline"
                  borderColor="maroon.300"
                  _hover={{ bg: "maroon.50" }}
                  height="88px"
                  width="160px"
                  display="flex"
                  flexDir="column"
                  justifyContent="center"
                  alignItems="center"
                  fontWeight="semibold"
                >
                  <span style={{ fontSize: 28, lineHeight: 1 }}>{c.emoji}</span>
                  <span style={{ marginTop: 6 }}>{c.label}</span>
                </Button>
              </RouterLink>
            ))}
          </SimpleGrid>
        </Box>
      </VStack>
    );
  }
  
  function StepBadge({ num, text }: { num: string; text: string }) {
    return (
       <HStack gap={2}>
        <Box
          bg="maroon.500"
          color="white"
          rounded="full"
          w="28px"
          h="28px"
          display="flex"
          alignItems="center"
          justifyContent="center"
          fontWeight="bold"
          fontSize="sm"
        >
          {num}
        </Box>
        <Text fontWeight="medium">{text}</Text>
      </HStack>
    );
  }
  