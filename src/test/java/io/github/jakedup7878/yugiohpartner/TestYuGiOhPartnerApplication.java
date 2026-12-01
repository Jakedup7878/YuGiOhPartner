package io.github.jakedup7878.yugiohpartner;

import org.springframework.boot.SpringApplication;

public class TestYuGiOhPartnerApplication {

	public static void main(String[] args) {
		SpringApplication.from(YuGiOhPartnerApplication::main).with(TestcontainersConfiguration.class).run(args);
	}

}
