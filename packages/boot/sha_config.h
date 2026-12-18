/* Only SHA-256 is used by the image verifier. */
#define MBEDTLS_SHA256_C
#ifdef _WIN32
#define MBEDTLS_PLATFORM_C
#endif
