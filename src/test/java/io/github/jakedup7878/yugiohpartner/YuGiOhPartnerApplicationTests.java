package io.github.jakedup7878.yugiohpartner;

import org.junit.jupiter.api.Test;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.context.annotation.Import;

@Import(TestcontainersConfiguration.class)
@SpringBootTest
class YuGiOhPartnerApplicationTests {

	@Test
	void contextLoads() {
	}

}
